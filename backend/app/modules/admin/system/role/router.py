from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import BusinessError
from app.database.dependencies import DBSession
from app.modules.admin.system.account.models import AdminAccount
from app.modules.admin.system.auth.service import revoke_admin_sessions
from app.modules.admin.system.log.service import log_change
from app.modules.admin.system.policy.changes import _bump_policy_revision, _notify_policy_change
from app.modules.admin.system.policy.dependencies import require_admin_permission
from app.modules.admin.system.policy.models import CasbinRule
from app.modules.admin.system.policy.schemas import (
    PermissionNode,
    PolicyPage,
)
from app.modules.admin.system.policy.service import GrantCatalog, RoleScope, load_scope
from app.modules.admin.system.role.models import AdminRole
from app.modules.admin.system.role.schemas import RoleCreate, RoleOption, RoleResponse, RoleUpdate
from app.modules.shared.log.sanitizer import pick

AUDIT_FIELDS = {"status", "code", "name"}
router = APIRouter()


def role_response(role: AdminRole, scope: RoleScope) -> RoleResponse:
    result = RoleResponse.model_validate(role)
    result.member_count = len(scope.members[role.code])
    result.manageable = scope.manages(role.code) and (scope.root or scope.actor != role.code)
    return result


@router.get(
    "/role-options",
    summary="查询可分配角色",
    description="返回当前管理员有权分配且处于启用状态的角色 ID 和名称，供账号表单单选。",
)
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


@router.get(
    "/role-permission-tree",
    summary="配置角色菜单和操作权限",
    description=(
        "返回角色授权编辑所需的菜单树、可选操作和权限依赖。此接口仅读取选项，授权随角色保存。"
    ),
)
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


@router.get(
    "/roles/{role_id}",
    summary="查询管理员角色详情",
    description=(
        "返回角色资料、成员数和可管理状态。仅对当前管理员可管理的普通角色返回已选菜单和操作。"
    ),
)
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
    before: dict = {}
    creating = isinstance(body, RoleCreate)
    if isinstance(body, RoleCreate):
        if body.code in scope.roles or body.code == "super_admin":
            raise BusinessError(409, "ROLE_CODE_EXISTS", "角色编码已存在")
        role = AdminRole(
            name=body.name, code=body.code, status=body.status, remark=body.remark or None
        )
        session.add(role)
    else:
        existing = await session.get(AdminRole, role_id)
        if not existing:
            raise HTTPException(404, "角色不存在")
        role = existing
        before = pick(role, AUDIT_FIELDS)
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
    after = pick(role, AUDIT_FIELDS)
    if creating or body.permissions is not None:
        if body.permissions is not None:
            scope.require(request, "system.role.grant")
        catalog = await GrantCatalog.load(session, request, lock=True)
        previous = scope.rules[role.code]
        rules = catalog.resolve(body.permissions or [], previous, scope)
        if not creating:
            before["permissions"] = [item.model_dump() for item in catalog.selected(previous)]
        after["permissions"] = [item.model_dump() for item in catalog.selected(rules)]
        await session.execute(
            delete(CasbinRule).where(CasbinRule.ptype == "p", CasbinRule.v0 == role.code)
        )
        session.add_all(
            CasbinRule(ptype="p", v0=role.code, v1=path, v2=method)
            for path, method in sorted(rules)
        )
    await log_change(
        session,
        request,
        admin,
        operation="create_role" if creating else "update_role",
        description=f"保存角色 {role.code}",
        params={"role_code": role.code},
        body=pick(body, AUDIT_FIELDS | {"permissions"}),
        before=before,
        after=after,
        response_status=201 if creating else 200,
    )
    try:
        await _bump_policy_revision(session)
        await session.commit()
    except IntegrityError as exc:
        raise BusinessError(409, "ROLE_CODE_EXISTS", "角色编码冲突") from exc
    await _notify_policy_change(request)
    return role_response(role, scope)


@router.post(
    "/roles",
    status_code=201,
    summary="创建管理员角色和授权",
    description=(
        "创建角色，可同时提交菜单和操作授权。"
        "授权范围不能超出当前管理员的权限，角色编码重复时返回 409。"
    ),
)
async def create_role(
    body: RoleCreate,
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.role.create", "角色管理"))
    ],
) -> RoleResponse:
    return await save_role(request, session, admin, body)


@router.patch(
    "/roles/{role_id}",
    summary="更新管理员角色和授权",
    description=(
        "修改角色资料或授权。省略 permissions 保留原授权，"
        "停用角色将撤销成员会话。超级管理员角色不能停用或修改授权。"
    ),
)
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


@router.delete(
    "/roles/{role_id}",
    status_code=204,
    summary="删除无成员角色",
    description="删除当前管理员有权管理的无成员角色。内置超级管理员角色或仍有成员的角色返回 409。",
)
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
    await log_change(
        session,
        request,
        admin,
        operation="delete_role",
        description=f"删除角色 {role.code}",
        params={"role_id": role_id},
        business_id=role.code,
        before=pick(role, AUDIT_FIELDS),
        response_status=204,
    )
    await session.commit()
    await _notify_policy_change(request)
