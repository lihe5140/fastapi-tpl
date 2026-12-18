from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.dependencies import get_db
from app.modules.admin_auth.models import AdminAccount
from app.modules.admin_menu.schemas import AdminMenuCreate, AdminMenuResponse, AdminMenuUpdate
from app.modules.admin_policy.dependencies import require_admin_permission
from app.modules.admin_policy.models import AdminMenu
from app.modules.system_log.service import add_operation_log

router = APIRouter(prefix="/admin/menus", tags=["菜单管理"])


def _to_response(menu: AdminMenu) -> AdminMenuResponse:
    return AdminMenuResponse(
        id=menu.id,
        parent_id=menu.parent_id,
        name=menu.name,
        path=menu.path,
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
                raise HTTPException(status_code=409, detail="Menu hierarchy contains a cycle")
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
    raise HTTPException(status_code=404, detail="Menu not found")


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
                detail="A menu cannot be moved under itself or one of its children",
            )
        if cursor_id in seen:
            raise HTTPException(status_code=409, detail="Menu hierarchy contains a cycle")
        seen.add(cursor_id)

        parent = await session.get(AdminMenu, cursor_id)
        if parent is None:
            raise HTTPException(status_code=404, detail="Parent menu not found")
        cursor_id = parent.parent_id


def _validate_permission_pair(permission_path: str | None, permission_method: str | None) -> None:
    if (permission_path is None) != (permission_method is None):
        raise HTTPException(
            status_code=422,
            detail="permission_path and permission_method must be provided together",
        )


@router.get(
    "",
    response_model=list[AdminMenuResponse],
    summary="查询菜单树",
    description="按同级排序值返回完整菜单树，包含启用和禁用状态的菜单。",
)
async def list_menus(
    session: AsyncSession = Depends(get_db),
    _admin: AdminAccount = Depends(require_admin_permission()),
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
    session: AsyncSession = Depends(get_db),
    _admin: AdminAccount = Depends(require_admin_permission()),
) -> AdminMenuResponse:
    return await _get_menu_response(session, menu_id)


@router.post(
    "",
    response_model=AdminMenuResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建菜单",
    description=(
        "创建菜单并可指定父级、路由和组件，"
        "也可填写关联 API 权限、排序值及状态。"
    ),
)
async def create_menu(
    body: AdminMenuCreate,
    request: Request,
    session: AsyncSession = Depends(get_db),
    admin: AdminAccount = Depends(require_admin_permission()),
) -> AdminMenuResponse:
    await _validate_parent(session, body.parent_id)
    menu = AdminMenu(**body.model_dump())
    session.add(menu)
    await session.flush()
    add_operation_log(
        session,
        request,
        admin,
        module="admin_menu",
        operation="create_menu",
        description=f"Created menu {menu.name}",
        params=body.model_dump(),
        response_status=status.HTTP_201_CREATED,
    )
    await session.commit()
    return await _get_menu_response(session, menu.id)


@router.patch(
    "/{menu_id}",
    response_model=AdminMenuResponse,
    summary="更新菜单",
    description=(
        "按请求中提供的字段更新菜单；"
        "修改父级时会检查菜单树是否形成循环。"
    ),
)
async def update_menu(
    menu_id: int,
    body: AdminMenuUpdate,
    request: Request,
    session: AsyncSession = Depends(get_db),
    admin: AdminAccount = Depends(require_admin_permission()),
) -> AdminMenuResponse:
    menu = await session.get(AdminMenu, menu_id, with_for_update=True)
    if menu is None:
        raise HTTPException(status_code=404, detail="Menu not found")

    changes = body.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="At least one menu field must be provided")
    if any(
        field in changes and changes[field] is None
        for field in ("name", "sort_order", "status")
    ):
        raise HTTPException(status_code=422, detail="name, sort_order and status cannot be null")

    if "parent_id" in changes:
        await _validate_parent(session, changes["parent_id"], current_menu_id=menu.id)

    final_permission_path = changes.get("permission_path", menu.permission_path)
    final_permission_method = changes.get("permission_method", menu.permission_method)
    _validate_permission_pair(final_permission_path, final_permission_method)

    for field, value in changes.items():
        setattr(menu, field, value)
    add_operation_log(
        session,
        request,
        admin,
        module="admin_menu",
        operation="update_menu",
        description=f"Updated menu {menu.name}",
        params={"menu_id": menu.id, **changes},
    )
    await session.commit()
    return await _get_menu_response(session, menu.id)


@router.delete(
    "/{menu_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="删除菜单",
    description=(
        "删除没有子菜单的菜单；"
        "删除父级菜单前，请先移动或删除其子菜单。"
    ),
)
async def delete_menu(
    menu_id: int,
    request: Request,
    session: AsyncSession = Depends(get_db),
    admin: AdminAccount = Depends(require_admin_permission()),
) -> None:
    menu = await session.get(AdminMenu, menu_id, with_for_update=True)
    if menu is None:
        raise HTTPException(status_code=404, detail="Menu not found")

    has_children = await session.scalar(
        select(AdminMenu.id).where(AdminMenu.parent_id == menu.id).limit(1)
    )
    if has_children is not None:
        raise HTTPException(
            status_code=409,
            detail="Move or delete child menus before deleting this menu",
        )

    add_operation_log(
        session,
        request,
        admin,
        module="admin_menu",
        operation="delete_menu",
        description=f"Deleted menu {menu.name}",
        params={"menu_id": menu.id, "name": menu.name},
        response_status=status.HTTP_204_NO_CONTENT,
    )
    await session.delete(menu)
    await session.commit()
