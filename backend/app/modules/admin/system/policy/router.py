from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError

from app.database.dependencies import DBSession
from app.modules.admin.system.account.models import AdminAccount
from app.modules.admin.system.log.service import add_operation_log
from app.modules.admin.system.policy.changes import _notify_policy_change
from app.modules.admin.system.policy.dependencies import require_admin_permission
from app.modules.admin.system.policy.models import AdminApiResource, CasbinRule
from app.modules.admin.system.policy.resources import keymatch_path, sync_resources
from app.modules.admin.system.policy.schemas import (
    CasbinRuleResponse,
    PermissionResourceResponse,
    PolicyPage,
    SyncResult,
)

router = APIRouter(tags=["角色与权限"])


@router.get(
    "/policies",
    summary="查询 Casbin 策略",
    description="读取数据库中保存的 Casbin 权限策略和角色继承关系。",
)
async def list_policies(
    session: DBSession,
    _admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.policy.list", "权限资源"))
    ],
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页记录数"),
    ptype: Literal["p", "g"] | None = Query(None, description="策略类型"),
) -> PolicyPage[CasbinRuleResponse]:
    query = select(CasbinRule)
    if ptype:
        query = query.where(CasbinRule.ptype == ptype)
    total = await session.scalar(select(func.count()).select_from(query.subquery()))
    rows = await session.scalars(
        query.order_by(CasbinRule.ptype, CasbinRule.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    items = [
        CasbinRuleResponse(
            id=row.id,
            ptype=row.ptype,
            values=[value for value in [row.v0, row.v1, row.v2, row.v3, row.v4, row.v5] if value],
        )
        for row in rows
    ]
    return PolicyPage(items=items, total=total or 0, page=page, page_size=page_size)


@router.get(
    "/policy-resources",
    summary="查询可授权 API 资源",
    description="查询数据库中的管理端 API 目录，默认仅返回有效资源。",
)
async def list_policy_resources(
    session: DBSession,
    _admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.policy.resources", "权限资源"))
    ],
    module: str = "",
    group_name: str = "",
    method: str = "",
    status: Literal["active", "inactive", "all"] = "active",
    keyword: str = "",
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页记录数"),
) -> PolicyPage[PermissionResourceResponse]:
    model = AdminApiResource
    query = select(model)
    if status != "all":
        query = query.where(model.status == status)
    if module:
        query = query.where(model.module == module)
    if group_name:
        query = query.where(model.group_name.contains(group_name, autoescape=True))
    if method:
        query = query.where(model.method == method.upper())
    if keyword:
        query = query.where(
            or_(
                *(
                    column.contains(keyword, autoescape=True)
                    for column in (model.name, model.path, model.code)
                )
            )
        )
    total = await session.scalar(select(func.count()).select_from(query.subquery()))
    rows = await session.scalars(
        query.order_by(model.module, model.group_name, model.sort, model.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return PolicyPage(
        items=[PermissionResourceResponse.model_validate(row) for row in rows],
        total=total or 0,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/policy-resources/{resource_id}/roles",
    summary="查询 API 资源关联角色",
    description=(
        "按资源 ID 查询匹配该路径和请求方法的角色编码，"
        "包含适用的通配授权。资源不存在返回 404，已失效返回 409。"
    ),
)
async def list_resource_roles(
    resource_id: int,
    session: DBSession,
    _admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.policy.resource_roles", "权限资源"))
    ],
) -> list[str]:
    resource = await session.get(AdminApiResource, resource_id)
    if resource is None:
        raise HTTPException(404, "权限资源不存在")
    if resource.status != "active":
        raise HTTPException(409, "权限资源已失效")
    paths = [keymatch_path(resource.path)]
    if resource.path.startswith("/api/v1/admin/"):
        paths.append("/api/v1/admin/*")
    query = (
        select(CasbinRule.v0)
        .where(
            CasbinRule.ptype == "p",
            CasbinRule.v1.in_(paths),
            CasbinRule.v2.in_([resource.method, "*"]),
        )
        .distinct()
        .order_by(CasbinRule.v0)
    )
    return list(await session.scalars(query))


@router.post(
    "/policy-resources/sync",
    summary="同步 API 权限资源",
    description="按当前服务路由更新目录，撤销已移除或变更接口的旧授权。",
)
async def sync_policy_resources(
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.policy.sync", "权限资源"))
    ],
) -> SyncResult:
    try:
        result = await sync_resources(session, request.app.state.permission_resources)
    except (IntegrityError, ValueError) as exc:
        raise HTTPException(409, "资源编码或路径冲突，请检查路由及历史资源。") from exc
    add_operation_log(
        session,
        request,
        admin,
        operation="sync_resources",
        description="同步 API 权限资源",
        params=result.model_dump(),
    )
    await session.commit()
    if result.revoked:
        await _notify_policy_change(request)
    return result
