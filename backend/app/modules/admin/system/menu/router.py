import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import CursorResult, delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.database.dependencies import DBSession
from app.modules.admin.permissions import ACTIONS, PROTECTED_CATALOGS
from app.modules.admin.system.account.models import AdminAccount
from app.modules.admin.system.auth.dependencies import CurrentAdmin
from app.modules.admin.system.log.service import log_change
from app.modules.admin.system.menu.models import AdminMenu
from app.modules.admin.system.menu.schemas import (
    AdminMenuCreate,
    AdminMenuResponse,
    AdminMenuUpdate,
    ProMenuItem,
    validate_menu_target,
)
from app.modules.admin.system.policy.dependencies import require_admin_permission
from app.modules.admin.system.policy.models import CasbinRule, PolicyRevision
from app.modules.admin.system.policy.resources import MENU_POLICY_ACTION, menu_policy_path
from app.modules.shared.log.sanitizer import pick

logger = logging.getLogger(__name__)
AUDIT_FIELDS = {
    "status",
    "icon",
    "parent_id",
    "menu_type",
    "sort_order",
    "name",
    "is_visible",
    "hide_children_in_menu",
    "flat_menu",
    "hide_in_breadcrumb",
    "code",
}
router = APIRouter(prefix="/menus")


def _to_response(menu: AdminMenu) -> AdminMenuResponse:
    return AdminMenuResponse(
        bound=menu.code in ACTIONS or menu.code in PROTECTED_CATALOGS,
        id=menu.id,
        code=menu.code,
        parent_id=menu.parent_id,
        name=menu.name,
        path=menu.path,
        icon=menu.icon,
        menu_type=menu.menu_type,
        is_visible=menu.is_visible,
        external_url=menu.external_url,
        target=menu.target,
        hide_children_in_menu=menu.hide_children_in_menu,
        flat_menu=menu.flat_menu,
        hide_in_breadcrumb=menu.hide_in_breadcrumb,
        component=menu.component,
        permission_path=menu.permission_path,
        permission_method=menu.permission_method,
        sort_order=menu.sort_order,
        status=menu.status,
        created_at=menu.created_at,
        updated_at=menu.updated_at,
    )


def _build_tree(menus: list[AdminMenu]) -> list[AdminMenuResponse]:
    by_id = {menu.id: menu for menu in menus}
    for menu in menus:
        seen = {menu.id}
        parent_id = menu.parent_id
        while parent_id is not None and parent_id in by_id:
            if parent_id in seen:
                raise HTTPException(status_code=409, detail="菜单层级存在循环引用")
            seen.add(parent_id)
            parent_id = by_id[parent_id].parent_id

    nodes = {menu.id: _to_response(menu) for menu in menus}
    roots: list[AdminMenuResponse] = []
    for menu in menus:
        node = nodes[menu.id]
        if menu.parent_id is None or menu.parent_id not in nodes:
            roots.append(node)
        else:
            nodes[menu.parent_id].children.append(node)
    return roots


async def _load_menu_tree(session: AsyncSession) -> list[AdminMenuResponse]:
    menus = (
        await session.scalars(
            select(AdminMenu).order_by(
                AdminMenu.parent_id,
                AdminMenu.sort_order,
                AdminMenu.id,
            )
        )
    ).all()
    return _build_tree(list(menus))


async def _get_menu_response(session: AsyncSession, menu_id: int) -> AdminMenuResponse:
    tree = await _load_menu_tree(session)
    pending = list(tree)
    while pending:
        menu = pending.pop()
        if menu.id == menu_id:
            return menu
        pending.extend(menu.children)
    raise HTTPException(status_code=404, detail="菜单不存在")


async def _validate_parent(
    session: AsyncSession,
    parent_id: int | None,
    current_menu_id: int | None = None,
) -> None:
    if parent_id is None:
        return

    seen: set[int] = set()
    cursor_id: int | None = parent_id
    while cursor_id is not None:
        if cursor_id == current_menu_id:
            raise HTTPException(
                status_code=409,
                detail="菜单不能移动到自身或其子菜单下面",
            )
        if cursor_id in seen:
            raise HTTPException(status_code=409, detail="菜单层级存在循环引用")
        seen.add(cursor_id)

        parent = await session.get(AdminMenu, cursor_id)
        if parent is None:
            raise HTTPException(status_code=404, detail="父级菜单不存在")
        if parent.menu_type == "link":
            raise HTTPException(422, "外链不能作为上级菜单")
        cursor_id = parent.parent_id


def _validate_permission_pair(permission_path: str | None, permission_method: str | None) -> None:
    if (permission_path is None) != (permission_method is None):
        raise HTTPException(
            status_code=422,
            detail="旧 API 权限关联字段 permission_path 和 permission_method 必须同时填写",
        )


async def _bump_policy_revision(session: AsyncSession) -> None:
    revision = await session.scalar(
        select(PolicyRevision).where(PolicyRevision.id == 1).with_for_update()
    )
    if revision is None:
        session.add(PolicyRevision(id=1, version=1))
    else:
        revision.version += 1


async def _notify_policy_change(request: Request) -> None:
    manager = request.app.state.policy_manager
    await manager.reload()
    try:
        await request.app.state.redis.publish(
            "fastapi-template:policy:changed", str(manager.revision)
        )
    except Exception:
        logger.exception("无法发布菜单权限变更通知")


def _filter_runtime_menu(
    menu: AdminMenuResponse,
    subject: str,
    policy_manager,
) -> ProMenuItem | None:
    if (menu.code == "assets" or menu.path == "/assets") and not get_settings().assets_enabled:
        return None
    if menu.status != "active" or not menu.is_visible:
        return None

    children = [
        visible
        for child in menu.children
        if (visible := _filter_runtime_menu(child, subject, policy_manager)) is not None
    ]
    allowed = policy_manager.enforce(
        subject,
        menu_policy_path(menu.code),
        MENU_POLICY_ACTION,
    )

    if menu.menu_type == "catalog":
        if not children:
            return None
    elif not allowed:
        return None

    path = menu.external_url if menu.menu_type == "link" else menu.path
    target = menu.target or ("_blank" if menu.menu_type == "link" else None)
    return ProMenuItem(
        code=menu.code,
        name=menu.name,
        path=path,
        icon=menu.icon,
        target=target,
        hide_children_in_menu=menu.hide_children_in_menu,
        flat_menu=menu.flat_menu,
        hide_in_breadcrumb=menu.hide_in_breadcrumb,
        children=children,
    )


@router.get(
    "/current",
    response_model=list[ProMenuItem],
    summary="获取当前管理员菜单",
    description=(
        "返回当前管理员通过 Casbin 菜单策略可访问的菜单树，"
        "数据结构可由 ProLayout 的 menu.request 使用。"
    ),
)
async def get_current_menus(
    request: Request,
    admin: CurrentAdmin,
    session: DBSession,
) -> list[ProMenuItem]:
    tree = await _load_menu_tree(session)
    policy_manager = request.app.state.policy_manager
    return [
        visible
        for menu in tree
        if (visible := _filter_runtime_menu(menu, str(admin.id), policy_manager)) is not None
    ]


@router.get(
    "",
    response_model=list[AdminMenuResponse],
    summary="查询菜单树",
    description="查询所有菜单项供管理员维护，包含禁用和隐藏状态的菜单。",
)
async def list_menus(
    session: DBSession,
    _admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.menu.list", "菜单管理"))
    ],
) -> list[AdminMenuResponse]:
    return await _load_menu_tree(session)


@router.get(
    "/{menu_id}",
    response_model=AdminMenuResponse,
    summary="查询菜单详情",
    description="根据菜单 ID 返回菜单信息及其所有子菜单。",
)
async def get_menu(
    menu_id: int,
    session: DBSession,
    _admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.menu.detail", "菜单管理"))
    ],
) -> AdminMenuResponse:
    return await _get_menu_response(session, menu_id)


@router.post(
    "",
    response_model=AdminMenuResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建菜单",
    description=("创建菜单并绑定前端静态路由编码；页面、目录和外链菜单的字段要求不同。"),
)
async def create_menu(
    body: AdminMenuCreate,
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.menu.create", "菜单管理"))
    ],
) -> AdminMenuResponse:
    await _validate_parent(session, body.parent_id)
    menu = AdminMenu(**body.model_dump())
    session.add(menu)
    try:
        await session.flush()
        await log_change(
            session,
            request,
            admin,
            module="admin_menu",
            operation="create_menu",
            description=f"Created menu {menu.code}",
            body=pick(body, AUDIT_FIELDS),
            after=pick(menu, AUDIT_FIELDS),
            params={"menu_id": menu.id, "code": menu.code, "menu_type": menu.menu_type},
            response_status=status.HTTP_201_CREATED,
        )
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        if "uq_admin_menu_code" in str(exc):
            raise HTTPException(status_code=409, detail="菜单编码已存在") from None
        raise
    return await _get_menu_response(session, menu.id)


@router.patch(
    "/{menu_id}",
    response_model=AdminMenuResponse,
    summary="更新菜单",
    description=(
        "更新菜单展示属性、静态路由映射或父级关系；修改菜单编码时会同步迁移对应的 Casbin 菜单授权。"
    ),
)
async def update_menu(
    menu_id: int,
    body: AdminMenuUpdate,
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.menu.update", "菜单管理"))
    ],
) -> AdminMenuResponse:
    menu = await session.get(AdminMenu, menu_id, with_for_update=True)
    if menu is None:
        raise HTTPException(status_code=404, detail="菜单不存在")

    changes = body.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="至少提供一个要更新的菜单字段")
    non_nullable_fields = (
        "code",
        "name",
        "menu_type",
        "is_visible",
        "hide_children_in_menu",
        "flat_menu",
        "hide_in_breadcrumb",
        "sort_order",
        "status",
    )
    if any(field in changes and changes[field] is None for field in non_nullable_fields):
        raise HTTPException(status_code=422, detail="必填菜单字段不能设置为 null")

    if menu.code in ACTIONS or menu.code in PROTECTED_CATALOGS:
        if (
            changes.get("code", menu.code) != menu.code
            or changes.get("menu_type", menu.menu_type) != menu.menu_type
        ):
            raise HTTPException(409, "已关联业务权限的菜单不允许更改编码或类型")
    if "parent_id" in changes:
        await _validate_parent(session, changes["parent_id"], current_menu_id=menu.id)

    final_menu_type = changes.get("menu_type", menu.menu_type)
    if final_menu_type == "link" and await session.scalar(
        select(AdminMenu.id).where(AdminMenu.parent_id == menu.id).limit(1)
    ):
        raise HTTPException(409, "请先移走子菜单，再改为外链")
    final_path = changes.get("path", menu.path)
    final_external_url = changes.get("external_url", menu.external_url)
    try:
        validate_menu_target(final_menu_type, final_path, final_external_url)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    _validate_permission_pair(
        changes.get("permission_path", menu.permission_path),
        changes.get("permission_method", menu.permission_method),
    )

    before = pick(menu, AUDIT_FIELDS)
    old_code = menu.code
    for field, value in changes.items():
        setattr(menu, field, value)
    policy_changed = False
    if menu.code != old_code:
        old_path = menu_policy_path(old_code)
        new_path = menu_policy_path(menu.code)
        old_grants = (
            await session.scalars(
                select(CasbinRule).where(
                    CasbinRule.ptype == "p",
                    CasbinRule.v1 == old_path,
                    CasbinRule.v2 == MENU_POLICY_ACTION,
                )
            )
        ).all()
        for grant in old_grants:
            duplicate = await session.scalar(
                select(CasbinRule.id).where(
                    CasbinRule.ptype == "p",
                    CasbinRule.v0 == grant.v0,
                    CasbinRule.v1 == new_path,
                    CasbinRule.v2 == MENU_POLICY_ACTION,
                )
            )
            if duplicate is None:
                grant.v1 = new_path
            else:
                await session.delete(grant)
        policy_changed = bool(old_grants)
        if policy_changed:
            await _bump_policy_revision(session)

    await log_change(
        session,
        request,
        admin,
        module="admin_menu",
        operation="update_menu",
        description=f"Updated menu {old_code} to {menu.code}",
        params={"menu_id": menu.id},
        body=pick(body, AUDIT_FIELDS),
        before=before,
        after=pick(menu, AUDIT_FIELDS),
    )
    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        if "uq_admin_menu_code" in str(exc):
            raise HTTPException(status_code=409, detail="菜单编码已存在") from None
        raise
    if policy_changed:
        await _notify_policy_change(request)
    return await _get_menu_response(session, menu.id)


@router.delete(
    "/{menu_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="删除菜单",
    description="删除没有子菜单的菜单，并清理关联的 Casbin 菜单授权。",
)
async def delete_menu(
    menu_id: int,
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.menu.delete", "菜单管理"))
    ],
) -> None:
    menu = await session.get(AdminMenu, menu_id, with_for_update=True)
    if menu is None:
        raise HTTPException(status_code=404, detail="菜单不存在")

    if menu.code in ACTIONS or menu.code in PROTECTED_CATALOGS:
        raise HTTPException(409, "该菜单已关联业务权限，请先解除映射或改为隐藏")
    has_children = await session.scalar(
        select(AdminMenu.id).where(AdminMenu.parent_id == menu.id).limit(1)
    )
    if has_children is not None:
        raise HTTPException(
            status_code=409,
            detail="删除父级菜单前，请先移动或删除其子菜单",
        )

    deleted_policies = await session.execute(
        delete(CasbinRule).where(
            CasbinRule.ptype == "p",
            CasbinRule.v1 == menu_policy_path(menu.code),
            CasbinRule.v2 == MENU_POLICY_ACTION,
        )
    )
    if isinstance(deleted_policies, CursorResult) and deleted_policies.rowcount:
        await _bump_policy_revision(session)
    await log_change(
        session,
        request,
        admin,
        module="admin_menu",
        operation="delete_menu",
        before=pick(menu, AUDIT_FIELDS),
        description=f"Deleted menu {menu.code}",
        params={"menu_id": menu.id, "code": menu.code},
        response_status=status.HTTP_204_NO_CONTENT,
    )
    await session.delete(menu)
    await session.commit()
    if isinstance(deleted_policies, CursorResult) and deleted_policies.rowcount:
        await _notify_policy_change(request)
