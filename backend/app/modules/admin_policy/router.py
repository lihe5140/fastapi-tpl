from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import delete, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.dependencies import DBSession
from app.modules.admin_auth.models import AdminAccount
from app.modules.admin_auth.service import revoke_admin_sessions
from app.modules.admin_policy.changes import _bump_policy_revision, _notify_policy_change
from app.modules.admin_policy.dependencies import require_admin_permission
from app.modules.admin_policy.models import AdminApiResource, AdminRole, CasbinRule
from app.modules.admin_policy.resources import keymatch_path, sync_resources
from app.modules.admin_policy.schemas import (
    CasbinRuleResponse,
    PermissionNode,
    PermissionResourceResponse,
    PolicyPage,
    RoleCreate,
    RoleOption,
    RoleResponse,
    RoleUpdate,
    SyncResult,
)
from app.modules.admin_policy.service import GrantCatalog, RoleScope, load_scope
from app.modules.system_log.service import add_operation_log

router = APIRouter(prefix="/admin", tags=["角色与权限"])


def role_response(role: AdminRole, scope: RoleScope) -> RoleResponse:
    result = RoleResponse.model_validate(role)
    result.member_count = len(scope.members[role.code])
    result.manageable = scope.manages(role.code) and (scope.root or scope.actor != role.code)
    return result


@router.get("/role-options", summary="查询可分配角色")
async def role_options(
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.role.options", "管理员账号"))
    ],
) -> list[RoleOption]:
    scope = await load_scope(session, admin.id)
    return [
        RoleOption.model_validate(r)
        for r in scope.roles.values()
        if r.status == "active" and scope.manages(r.code)
    ]


@router.get("/role-permission-tree", summary="配置角色菜单和操作权限")
async def permission_tree(
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.role.grant", "角色管理"))
    ],
) -> list[PermissionNode]:
    scope = await load_scope(session, admin.id)
    return (await GrantCatalog.load(session, request)).tree(scope)


@router.get(
    "/roles",
    summary="查询管理员角色",
    description="传入 page 或 page_size 时返回分页结果，均不传时兼容原有列表格式。",
)
async def list_roles(
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.role.list", "角色管理"))
    ],
    keyword: str = Query("", description="角色名称、编码或备注关键词"),
    status: Literal["active", "disabled"] | None = Query(None, description="角色状态"),
    page: int | None = Query(None, ge=1, description="页码，默认第 1 页"),
    page_size: int | None = Query(None, ge=1, le=100, description="每页条数，默认 20 条"),
) -> PolicyPage[RoleResponse] | list[RoleResponse]:
    scope = await load_scope(session, admin.id)
    keyword = keyword.strip().casefold()
    result = []
    for role in scope.roles.values():
        if status and role.status != status:
            continue
        if keyword and not any(
            keyword in value.casefold() for value in (role.name, role.code, role.remark or "")
        ):
            continue
        result.append(role)
    if page is None and page_size is None:
        return [role_response(role, scope) for role in result]
    page = page or 1
    page_size = page_size or 20
    start = (page - 1) * page_size
    return PolicyPage(
        items=[role_response(role, scope) for role in result[start : start + page_size]],
        total=len(result),
        page=page,
        page_size=page_size,
    )


@router.get("/roles/{role_id}", summary="查询管理员角色详情")
async def get_role(
    role_id: int,
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.role.detail", "角色管理"))
    ],
) -> RoleResponse:
    scope = await load_scope(session, admin.id)
    role = await session.get(AdminRole, role_id)
    if not role:
        raise HTTPException(404, "角色不存在")
    result = role_response(role, scope)
    if role.code != "super_admin" and scope.manages(role.code):
        catalog = await GrantCatalog.load(session, request)
        result.permissions = catalog.selected(scope.rules[role.code])
    return result


async def save_role(
    request: Request,
    session: AsyncSession,
    admin: AdminAccount,
    body: RoleUpdate,
    role_id: int | None = None,
) -> RoleResponse:
    scope = await load_scope(session, admin.id, lock=True)
    creating = isinstance(body, RoleCreate)
    if isinstance(body, RoleCreate):
        if body.code in scope.roles or body.code == "super_admin":
            raise HTTPException(409, "角色编码已存在")
        role = AdminRole(
            name=body.name, code=body.code, status=body.status, remark=body.remark or None
        )
        session.add(role)
    else:
        existing = await session.get(AdminRole, role_id)
        if not existing:
            raise HTTPException(404, "角色不存在")
        role = existing
        if not role_response(role, scope).manageable:
            raise HTTPException(403, "无法修改该角色")
        if role.code == "super_admin" and (
            body.status == "disabled" or body.permissions is not None
        ):
            raise HTTPException(409, "超级管理员不能停用或修改授权")
        if "remark" in body.model_fields_set:
            role.remark = body.remark or None
        if body.name is not None:
            role.name = body.name
        if body.status is not None and body.status != role.status:
            role.status = body.status
            if role.status == "disabled":
                accounts = await session.scalars(
                    select(AdminAccount)
                    .where(AdminAccount.id.in_(scope.members[role.code]))
                    .with_for_update()
                )
                for account in accounts:
                    await revoke_admin_sessions(session, account)
    scope.require(request, "system.role.create" if creating else "system.role.update")
    if creating or body.permissions is not None:
        if body.permissions is not None:
            scope.require(request, "system.role.grant")
        catalog = await GrantCatalog.load(session, request, lock=True)
        previous = scope.rules[role.code]
        rules = catalog.resolve(body.permissions or [], previous, scope)
        await session.execute(
            delete(CasbinRule).where(CasbinRule.ptype == "p", CasbinRule.v0 == role.code)
        )
        session.add_all(
            CasbinRule(ptype="p", v0=role.code, v1=path, v2=method)
            for path, method in sorted(rules)
        )
    add_operation_log(
        session,
        request,
        admin,
        operation="create_role" if creating else "update_role",
        description=f"保存角色 {role.code}",
        params={"role_code": role.code, **body.model_dump(exclude_unset=True)},
        response_status=201 if creating else 200,
    )
    try:
        await _bump_policy_revision(session)
        await session.commit()
    except IntegrityError as exc:
        raise HTTPException(409, "角色编码冲突") from exc
    await _notify_policy_change(request)
    return role_response(role, scope)


@router.post("/roles", status_code=201, summary="创建管理员角色和授权")
async def create_role(
    body: RoleCreate,
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.role.create", "角色管理"))
    ],
) -> RoleResponse:
    return await save_role(request, session, admin, body)


@router.patch("/roles/{role_id}", summary="更新管理员角色和授权")
async def update_role(
    role_id: int,
    body: RoleUpdate,
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.role.update", "角色管理"))
    ],
) -> RoleResponse:
    return await save_role(request, session, admin, body, role_id)


@router.delete("/roles/{role_id}", status_code=204, summary="删除无成员角色")
async def delete_role(
    role_id: int,
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.role.delete", "角色管理"))
    ],
) -> None:
    scope = await load_scope(session, admin.id, lock=True)
    scope.require(request, "system.role.delete")
    role = await session.get(AdminRole, role_id)
    if not role:
        raise HTTPException(404, "角色不存在")
    if role.code == "super_admin" or scope.members[role.code]:
        raise HTTPException(409, "内置超级管理员或仍有成员的角色不能删除")
    if not scope.manages(role.code):
        raise HTTPException(403, "无法删除该角色")
    await session.execute(
        delete(CasbinRule).where(CasbinRule.ptype == "p", CasbinRule.v0 == role.code)
    )
    await session.delete(role)
    await _bump_policy_revision(session)
    add_operation_log(
        session,
        request,
        admin,
        operation="delete_role",
        description=f"删除角色 {role.code}",
        params={"role_id": role_id},
        response_status=204,
    )
    await session.commit()
    await _notify_policy_change(request)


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


@router.get("/policy-resources/{resource_id}/roles", summary="查询 API 资源关联角色")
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
    except IntegrityError as exc:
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
