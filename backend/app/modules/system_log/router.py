from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.dependencies import get_db
from app.modules.admin_auth.models import AdminAccount
from app.modules.admin_policy.dependencies import require_admin_permission
from app.modules.system_log.models import LoginLog, OperationLog
from app.modules.system_log.schemas import (
    LoginLogPage,
    LoginLogResponse,
    OperationLogPage,
    OperationLogResponse,
)

router = APIRouter(prefix="/admin/logs", tags=["system-logs"])


@router.get("/login", response_model=LoginLogPage)
async def list_login_logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    account_type: str | None = Query(default=None, pattern=r"^(admin|user)$"),
    account_id: int | None = Query(default=None, ge=1),
    session: AsyncSession = Depends(get_db),
    _admin: AdminAccount = Depends(require_admin_permission()),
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
        items=[LoginLogResponse.model_validate(row) for row in rows],
        total=total or 0,
        page=page,
        page_size=page_size,
    )


@router.get("/operation", response_model=OperationLogPage)
async def list_operation_logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    account_type: str | None = Query(default=None, pattern=r"^(admin|user)$"),
    account_id: int | None = Query(default=None, ge=1),
    module: str | None = Query(default=None, max_length=64),
    session: AsyncSession = Depends(get_db),
    _admin: AdminAccount = Depends(require_admin_permission()),
) -> OperationLogPage:
    filters = []
    if account_type:
        filters.append(OperationLog.account_type == account_type)
    if account_id is not None:
        filters.append(OperationLog.account_id == account_id)
    if module:
        filters.append(OperationLog.module == module)
    total = await session.scalar(
        select(func.count()).select_from(OperationLog).where(*filters)
    )
    rows = (
        await session.scalars(
            select(OperationLog)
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
