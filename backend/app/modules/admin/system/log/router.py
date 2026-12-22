from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import defer

from app.database.dependencies import DBSession
from app.modules.admin.system.account.models import AdminAccount
from app.modules.admin.system.log.schemas import (
    LoginLogPage,
    LoginLogResponse,
    OperationDetail,
    OperationLogPage,
    OperationLogResponse,
    OperationPayload,
)
from app.modules.admin.system.policy.dependencies import require_admin_permission
from app.modules.shared.log.models import LoginLog, OperationLog
from app.modules.shared.user.account.masking import mask

operation_query = select(OperationLog).options(
    defer(OperationLog.request_body), defer(OperationLog.changes)
)
router = APIRouter(prefix="/logs")


@router.get(
    "/login",
    response_model=LoginLogPage,
    summary="分页查询登录日志",
    description=("按时间倒序查询管理员和用户的登录事件，可按账号类型及账号 ID 筛选。"),
)
async def list_login_logs(
    session: DBSession,
    _admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.log.login", "审计日志"))
    ],
    page: int = Query(default=1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页记录数，范围为 1 到 100"),
    account_type: str | None = Query(
        default=None,
        pattern=r"^(admin|user)$",
        description="账号类型：admin 管理员，user 用户",
    ),
    account_id: int | None = Query(default=None, ge=1, description="账号 ID"),
) -> LoginLogPage:
    filters = []
    if account_type:
        filters.append(LoginLog.account_type == account_type)
    if account_id is not None:
        filters.append(LoginLog.account_id == account_id)
    total = await session.scalar(select(func.count()).select_from(LoginLog).where(*filters))
    rows = (
        await session.scalars(
            select(LoginLog)
            .where(*filters)
            .order_by(LoginLog.created_at.desc(), LoginLog.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    return LoginLogPage(
        items=[
            LoginLogResponse.model_validate(row).model_copy(
                update={"username": mask(row.username)} if row.account_type == "user" else {}
            )
            for row in rows
        ],
        total=total or 0,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/operation",
    response_model=OperationLogPage,
    summary="分页查询操作日志",
    description=("按时间倒序查询后台操作审计记录，可按账号类型、账号 ID 和业务模块筛选。"),
)
async def list_operation_logs(
    session: DBSession,
    _admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.log.operation", "审计日志"))
    ],
    page: int = Query(default=1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页记录数，范围为 1 到 100"),
    account_type: str | None = Query(
        default=None,
        pattern=r"^(admin|user|system)$",
        description="账号类型：admin 管理员，user 用户，system 系统",
    ),
    account_id: int | None = Query(default=None, ge=1, description="账号 ID"),
    request_id: str | None = Query(None, max_length=64, description="请求追踪 ID"),
    business_id: str | None = Query(None, max_length=64, description="业务对象标识"),
    module: str | None = Query(default=None, max_length=64, description="业务模块名称"),
) -> OperationLogPage:
    filters = []
    if account_type:
        filters.append(OperationLog.account_type == account_type)
    if account_id is not None:
        filters.append(OperationLog.account_id == account_id)
    if request_id:
        filters.append(OperationLog.request_id == request_id)
    if business_id:
        filters.append(OperationLog.business_id == business_id)
    if module:
        filters.append(OperationLog.module == module)
    total = await session.scalar(select(func.count()).select_from(OperationLog).where(*filters))
    rows = (
        await session.scalars(
            operation_query.options(
                defer(OperationLog.user_agent), defer(OperationLog.error_message)
            )
            .where(*filters)
            .order_by(OperationLog.created_at.desc(), OperationLog.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    return OperationLogPage(
        items=[OperationLogResponse.model_validate(row) for row in rows],
        total=total or 0,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/operation/{log_id}",
    summary="查看操作日志详情",
    description="按日志 ID 查看请求元数据与安全摘要，不包含请求载荷或变更值。",
)
async def operation_detail(
    log_id: int,
    session: DBSession,
    _admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.log.operation.detail", "审计日志"))
    ],
) -> OperationDetail:
    row = await session.scalar(operation_query.where(OperationLog.id == log_id))
    if row is None:
        raise HTTPException(404, "操作日志不存在")
    return OperationDetail.model_validate(row)


@router.get(
    "/operation/{log_id}/payload",
    summary="查看操作载荷与变更",
    description="仅返回已脱敏的请求载荷和变更字段，未采集或历史记录返回空值。",
)
async def operation_payload(
    log_id: int,
    session: DBSession,
    _admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.log.operation.payload", "审计日志"))
    ],
) -> OperationPayload:
    row = (
        await session.execute(
            select(OperationLog.request_body, OperationLog.changes).where(OperationLog.id == log_id)
        )
    ).one_or_none()
    if row is None:
        raise HTTPException(404, "操作日志不存在")
    return OperationPayload(request_body=row.request_body, changes=row.changes)
