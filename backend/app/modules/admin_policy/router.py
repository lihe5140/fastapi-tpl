import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.dependencies import get_db
from app.modules.admin_auth.models import AdminAccount
from app.modules.admin_policy.dependencies import require_admin_permission
from app.modules.admin_policy.models import AdminMenu, AdminRole, CasbinRule, PolicyRevision
from app.modules.admin_policy.resources import (
    MENU_POLICY_ACTION,
    PERMISSION_RESOURCES,
    menu_policy_path,
    resource_key,
)
from app.modules.admin_policy.schemas import (
    CasbinRuleResponse,
    PermissionResourceResponse,
    RoleBindingsUpdate,
    RoleCreate,
    RoleMenusResponse,
    RoleMenusUpdate,
    RolePermissionsUpdate,
    RoleResponse,
    RoleUpdate,
)
from app.modules.system_log.service import add_operation_log

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/admin", tags=["角色与权限"])


async def _bump_policy_revision(session: AsyncSession) -> None:
    revision = await session.scalar(
        select(PolicyRevision).where(PolicyRevision.id == 1).with_for_update()
    )
    if revision is None:
        session.add(PolicyRevision(id=1, version=1))
    else:
        revision.version += 1
    await session.flush()


async def _notify_policy_change(request: Request) -> None:
    manager = request.app.state.policy_manager
    await manager.reload()
    try:
        await request.app.state.redis.publish(
            "fastapi-template:policy:changed", str(manager.revision)
        )
    except Exception:
        # Workers reconcile against policy_revision in MySQL every five seconds.
        logger.exception("Could not publish policy-change notification")


@router.get(
    "/roles",
    response_model=list[RoleResponse],
    summary="查询管理员角色",
    description="按角色 ID 顺序返回系统中已配置的管理员角色。",
)
async def list_roles(
    session: AsyncSession = Depends(get_db),
    _admin: AdminAccount = Depends(require_admin_permission()),
) -> list[RoleResponse]:
    roles = (await session.scalars(select(AdminRole).order_by(AdminRole.id))).all()
    return [RoleResponse.model_validate(role) for role in roles]


@router.post(
    "/roles",
    response_model=RoleResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建管理员角色",
    description="创建一个新的管理员角色；角色编码必须唯一。",
)
async def create_role(
    body: RoleCreate,
    request: Request,
    session: AsyncSession = Depends(get_db),
    admin: AdminAccount = Depends(require_admin_permission()),
) -> RoleResponse:
    role = AdminRole(name=body.name.strip(), code=body.code, status="active")
    session.add(role)
    add_operation_log(
        session,
        request,
        admin,
        operation="create_role",
        description=f"Created role {body.code}",
        params={"code": body.code},
        response_status=201,
    )
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Role code already exists") from None
    await session.refresh(role)
    return RoleResponse.model_validate(role)


@router.get(
    "/roles/{role_id}",
    response_model=RoleResponse,
    summary="查询管理员角色详情",
    description="根据角色 ID 返回角色名称、编码、状态和创建时间。",
)
async def get_role(
    role_id: int,
    session: AsyncSession = Depends(get_db),
    _admin: AdminAccount = Depends(require_admin_permission()),
) -> RoleResponse:
    role = await session.get(AdminRole, role_id)
    if role is None:
        raise HTTPException(status_code=404, detail="Role not found")
    return RoleResponse.model_validate(role)


@router.patch(
    "/roles/{role_id}",
    response_model=RoleResponse,
    summary="更新管理员角色",
    description="修改角色名称或启用状态；内置超级管理员角色不能被禁用。",
)
async def update_role(
    role_id: int,
    body: RoleUpdate,
    request: Request,
    session: AsyncSession = Depends(get_db),
    admin: AdminAccount = Depends(require_admin_permission()),
) -> RoleResponse:
    role = await session.get(AdminRole, role_id, with_for_update=True)
    if role is None:
        raise HTTPException(status_code=404, detail="Role not found")
    if role.code == "super_admin" and body.status == "disabled":
        raise HTTPException(status_code=409, detail="The super_admin role cannot be disabled")

    if body.name is not None:
        role.name = body.name.strip()
    if body.status is not None:
        role.status = body.status
        if body.status == "disabled":
            await session.execute(
                delete(CasbinRule).where(
                    CasbinRule.ptype == "g",
                    CasbinRule.v1 == role.code,
                )
            )
            await _bump_policy_revision(session)
    add_operation_log(
        session,
        request,
        admin,
        operation="update_role",
        description=f"Updated role {role.code}",
        params=body.model_dump(exclude_unset=True),
    )
    await session.commit()
    await session.refresh(role)
    if body.status == "disabled":
        await _notify_policy_change(request)
    return RoleResponse.model_validate(role)


@router.delete(
    "/roles/{role_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="删除管理员角色",
    description=(
        "删除角色及其 Casbin 成员关系和权限策略；"
        "内置超级管理员角色不能删除。"
    ),
)
async def delete_role(
    role_id: int,
    request: Request,
    session: AsyncSession = Depends(get_db),
    admin: AdminAccount = Depends(require_admin_permission()),
) -> None:
    role = await session.get(AdminRole, role_id, with_for_update=True)
    if role is None:
        raise HTTPException(status_code=404, detail="Role not found")
    if role.code == "super_admin":
        raise HTTPException(status_code=409, detail="The super_admin role cannot be deleted")
    await session.execute(
        delete(CasbinRule).where(
            (CasbinRule.ptype == "g") & (CasbinRule.v1 == role.code)
            | (CasbinRule.ptype == "p") & (CasbinRule.v0 == role.code)
        )
    )
    await session.delete(role)
    await _bump_policy_revision(session)
    add_operation_log(
        session,
        request,
        admin,
        operation="delete_role",
        description=f"Deleted role {role.code}",
        params={"role_id": role_id, "code": role.code},
        response_status=204,
    )
    await session.commit()
    await _notify_policy_change(request)


@router.put(
    "/roles/{role_id}/bindings",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="设置角色成员",
    description=(
        "整体替换角色绑定的管理员账号；"
        "超级管理员角色必须至少保留一名成员。"
    ),
)
async def set_role_bindings(
    role_id: int,
    body: RoleBindingsUpdate,
    request: Request,
    session: AsyncSession = Depends(get_db),
    admin: AdminAccount = Depends(require_admin_permission()),
) -> None:
    role = await session.get(AdminRole, role_id, with_for_update=True)
    if role is None:
        raise HTTPException(status_code=404, detail="Role not found")
    if role.status != "active":
        raise HTTPException(status_code=409, detail="Cannot bind accounts to a disabled role")

    admin_ids = sorted(set(body.admin_ids))
    if role.code == "super_admin" and not admin_ids:
        raise HTTPException(status_code=409, detail="At least one super administrator is required")
    if admin_ids:
        found_ids = set(
            (await session.scalars(
                select(AdminAccount.id).where(
                    AdminAccount.id.in_(admin_ids),
                    AdminAccount.status == "active",
                    AdminAccount.deleted_at.is_(None),
                )
            )).all()
        )
        if found_ids != set(admin_ids):
            raise HTTPException(status_code=422, detail="One or more administrator accounts are invalid")

    await session.execute(
        delete(CasbinRule).where(CasbinRule.ptype == "g", CasbinRule.v1 == role.code)
    )
    session.add_all(
        CasbinRule(ptype="g", v0=str(admin_id), v1=role.code)
        for admin_id in admin_ids
    )
    await _bump_policy_revision(session)
    add_operation_log(
        session,
        request,
        admin,
        operation="set_role_bindings",
        description=f"Changed administrator bindings for role {role.code}",
        params={"role_id": role_id, "admin_count": len(admin_ids)},
        response_status=204,
    )
    await session.commit()
    await _notify_policy_change(request)


@router.put(
    "/roles/{role_id}/permissions",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="设置角色 API 权限",
    description=(
        "整体替换角色可访问的 API 权限；权限必须来自已注册的 API 资源，"
        "超级管理员策略不可修改。"
    ),
)
async def set_role_permissions(
    role_id: int,
    body: RolePermissionsUpdate,
    request: Request,
    session: AsyncSession = Depends(get_db),
    admin: AdminAccount = Depends(require_admin_permission()),
) -> None:
    role = await session.get(AdminRole, role_id, with_for_update=True)
    if role is None:
        raise HTTPException(status_code=404, detail="Role not found")
    if role.status != "active":
        raise HTTPException(status_code=409, detail="Cannot assign permissions to a disabled role")
    if role.code == "super_admin":
        raise HTTPException(
            status_code=409,
            detail="The built-in super_admin policy cannot be replaced",
        )

    permissions: set[tuple[str, str]] = set()
    for grant in body.permissions:
        try:
            permissions.add(resource_key(grant.method, grant.path))
        except ValueError:
            raise HTTPException(
                status_code=422,
                detail=f"Unregistered permission resource: {grant.method} {grant.path}",
            ) from None

    await session.execute(
        delete(CasbinRule).where(
            CasbinRule.ptype == "p",
            CasbinRule.v0 == role.code,
            CasbinRule.v2 != MENU_POLICY_ACTION,
        )
    )
    session.add_all(
        CasbinRule(ptype="p", v0=role.code, v1=path, v2=method)
        for method, path in sorted(permissions)
    )
    await _bump_policy_revision(session)
    add_operation_log(
        session,
        request,
        admin,
        operation="set_role_permissions",
        description=f"Changed API permissions for role {role.code}",
        params={"role_id": role_id, "permission_count": len(permissions)},
        response_status=204,
    )
    await session.commit()
    await _notify_policy_change(request)


@router.get(
    "/roles/{role_id}/menus",
    response_model=RoleMenusResponse,
    summary="查询角色菜单权限",
    description="返回指定角色已授权的菜单编码，可用于回显菜单授权配置。",
)
async def get_role_menus(
    role_id: int,
    session: AsyncSession = Depends(get_db),
    _admin: AdminAccount = Depends(require_admin_permission()),
) -> RoleMenusResponse:
    role = await session.get(AdminRole, role_id)
    if role is None:
        raise HTTPException(status_code=404, detail="角色不存在")

    if role.code == "super_admin":
        codes = (
            await session.scalars(select(AdminMenu.code).order_by(AdminMenu.code))
        ).all()
        return RoleMenusResponse(
            role_id=role.id,
            role_code=role.code,
            menu_codes=list(codes),
        )

    paths = (
        await session.scalars(
            select(CasbinRule.v1).where(
                CasbinRule.ptype == "p",
                CasbinRule.v0 == role.code,
                CasbinRule.v2 == MENU_POLICY_ACTION,
            )
        )
    ).all()
    prefix = "/__menu__/"
    return RoleMenusResponse(
        role_id=role.id,
        role_code=role.code,
        menu_codes=sorted(path.removeprefix(prefix) for path in paths if path.startswith(prefix)),
    )


@router.put(
    "/roles/{role_id}/menus",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="设置角色菜单权限",
    description=(
        "整体替换指定角色的菜单可见权限，菜单编码来自菜单管理；"
        "超级管理员的内置菜单授权不可修改。"
    ),
)
async def set_role_menus(
    role_id: int,
    body: RoleMenusUpdate,
    request: Request,
    session: AsyncSession = Depends(get_db),
    admin: AdminAccount = Depends(require_admin_permission()),
) -> None:
    role = await session.get(AdminRole, role_id, with_for_update=True)
    if role is None:
        raise HTTPException(status_code=404, detail="角色不存在")
    if role.status != "active":
        raise HTTPException(status_code=409, detail="不能为已停用角色分配菜单")
    if role.code == "super_admin":
        raise HTTPException(status_code=409, detail="超级管理员的内置菜单授权不可修改")

    menu_codes = sorted(set(body.menu_codes))
    if menu_codes:
        existing_codes = set(
            (
                await session.scalars(
                    select(AdminMenu.code).where(AdminMenu.code.in_(menu_codes))
                )
            ).all()
        )
        if existing_codes != set(menu_codes):
            unknown_codes = sorted(set(menu_codes) - existing_codes)
            raise HTTPException(
                status_code=422,
                detail=f"菜单编码不存在：{', '.join(unknown_codes)}",
            )

    await session.execute(
        delete(CasbinRule).where(
            CasbinRule.ptype == "p",
            CasbinRule.v0 == role.code,
            CasbinRule.v2 == MENU_POLICY_ACTION,
        )
    )
    session.add_all(
        CasbinRule(
            ptype="p",
            v0=role.code,
            v1=menu_policy_path(code),
            v2=MENU_POLICY_ACTION,
        )
        for code in menu_codes
    )
    await _bump_policy_revision(session)
    add_operation_log(
        session,
        request,
        admin,
        operation="set_role_menus",
        description=f"Changed menu permissions for role {role.code}",
        params={"role_id": role_id, "menu_count": len(menu_codes)},
        response_status=status.HTTP_204_NO_CONTENT,
    )
    await session.commit()
    await _notify_policy_change(request)


@router.get(
    "/policies",
    response_model=list[CasbinRuleResponse],
    summary="查询 Casbin 策略",
    description="读取数据库中保存的 Casbin 权限策略和角色继承关系。",
)
async def list_policies(
    session: AsyncSession = Depends(get_db),
    _admin: AdminAccount = Depends(require_admin_permission()),
) -> list[CasbinRuleResponse]:
    rows = (await session.scalars(select(CasbinRule).order_by(CasbinRule.ptype, CasbinRule.id))).all()
    return [
        CasbinRuleResponse(
            id=row.id,
            ptype=row.ptype,
            values=[value for value in [row.v0, row.v1, row.v2, row.v3, row.v4, row.v5] if value],
        )
        for row in rows
    ]


@router.get(
    "/policy-resources",
    response_model=list[PermissionResourceResponse],
    summary="查询可授权 API 资源",
    description=(
        "返回代码中注册的 API 方法、路径和名称，"
        "角色权限配置只能选择这些资源。"
    ),
)
async def list_policy_resources(
    _admin: AdminAccount = Depends(require_admin_permission()),
) -> list[PermissionResourceResponse]:
    return [
        PermissionResourceResponse(method=item.method, path=item.path, name=item.name)
        for item in PERMISSION_RESOURCES
    ]
