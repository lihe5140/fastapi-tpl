from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import ColumnElement, delete, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import BusinessError
from app.core.security import hash_password
from app.core.time import china_now
from app.database.dependencies import DBSession
from app.modules.admin.system.account.models import AdminAccount, AdminProfile
from app.modules.admin.system.account.schemas import (
    AdminAccountPage,
    AdminAccountResponse,
    AdminCreate,
    AdminStatusUpdate,
    AdminUpdate,
)
from app.modules.admin.system.auth.schemas import NewPassword
from app.modules.admin.system.auth.service import revoke_admin_sessions
from app.modules.admin.system.department import service as departments
from app.modules.admin.system.department.models import Department
from app.modules.admin.system.log.service import add_operation_log, log_change
from app.modules.admin.system.policy.changes import _bump_policy_revision, _notify_policy_change
from app.modules.admin.system.policy.dependencies import require_admin_permission
from app.modules.admin.system.policy.models import CasbinRule
from app.modules.admin.system.policy.service import RoleScope, load_scope
from app.modules.admin.system.role.models import AdminRole
from app.modules.shared.log.sanitizer import pick

router = APIRouter(prefix="/accounts")


def account_roles(scope: RoleScope, account_id: int) -> list[str]:
    return [code for code, ids in scope.members.items() if account_id in ids]


def account_response(account: AdminAccount, scope: RoleScope) -> AdminAccountResponse:
    result = AdminAccountResponse.model_validate(account)
    codes = account_roles(scope, account.id)
    result.manageable = all(scope.manages(code) for code in codes)
    if len(codes) == 1 and codes[0] in scope.roles:
        role = scope.roles[codes[0]]
        result.role_id = role.id
        result.role_name = role.name + ("（已停用）" if role.status == "disabled" else "")
    elif codes:
        result.role_name = "请重新分配角色"
    return result


async def target(session: AsyncSession, scope: RoleScope, account_id: int) -> AdminAccount:
    account = await session.get(
        AdminAccount, account_id, with_for_update=True, populate_existing=True
    )
    if not account or account.deleted_at is not None:
        raise HTTPException(404, "管理员账号不存在")
    if not account_response(account, scope).manageable:
        raise HTTPException(403, "无法管理该账号")
    return account


def assignable(scope: RoleScope, role_id: int) -> AdminRole:
    role = next((r for r in scope.roles.values() if r.id == role_id), None)
    if not role or role.status != "active":
        raise HTTPException(422, "请选择启用中的角色")
    if not scope.manages(role.code):
        raise HTTPException(403, "无法分配该角色")
    return role


@router.get(
    "",
    summary="分页查询管理员账号",
    description=(
        "按账号、联系方式、角色、部门和状态筛选管理员。"
        "部门 ID 为 0 表示未分配，可选择包含下级部门。"
    ),
)
async def list_accounts(
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.account.list", "管理员账号"))
    ],
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页记录数"),
    keyword: str = Query("", description="账号、邮箱或手机号关键词"),
    role_name: str = Query("", description="所属角色名称关键词"),
    department_id: int | None = Query(None, ge=0, description="部门 ID，零表示未分配"),
    include_children: bool = Query(False, description="是否包含下级部门"),
    status: Literal["active", "disabled"] | None = Query(None, description="账号状态"),
) -> AdminAccountPage:
    scope = await load_scope(session, admin.id)
    filters: list[ColumnElement[bool]] = [AdminAccount.deleted_at.is_(None)]
    tree = await departments.departments(session)
    if department_id == 0:
        filters.append(AdminProfile.department_id.is_(None))
    elif department_id:
        ids = [
            i
            for i in tree
            if i == department_id
            or (include_children and department_id in departments.path(tree, i))
        ]
        filters.append(AdminProfile.department_id.in_(ids))
    if keyword := keyword.strip():
        filters.append(
            or_(
                AdminAccount.username.contains(keyword, autoescape=True),
                AdminAccount.email.contains(keyword, autoescape=True),
                AdminAccount.mobile.contains(keyword, autoescape=True),
            )
        )
    if status:
        filters.append(AdminAccount.status == status)
    if role_name := role_name.strip().casefold():
        member_ids = {
            member_id
            for role in scope.roles.values()
            if role_name in role.name.casefold()
            for member_id in scope.members[role.code]
        }
        filters.append(AdminAccount.id.in_(member_ids))
    query = (
        select(AdminAccount, AdminProfile.department_id)
        .outerjoin(AdminProfile, AdminProfile.admin_id == AdminAccount.id)
        .where(*filters)
    )
    total = await session.scalar(select(func.count()).select_from(query.subquery()))
    rows = await session.execute(
        query.order_by(AdminAccount.id.desc()).offset((page - 1) * page_size).limit(page_size)
    )
    items = []
    for account, key in rows:
        result = account_response(account, scope)
        result.department_id = key
        result.department_path = departments.label(tree, key)
        items.append(result)
    return AdminAccountPage(
        department_options=departments.options(tree),
        items=items,
        total=total or 0,
        page=page,
        page_size=page_size,
    )


async def save_account(
    session: AsyncSession,
    request: Request,
    actor: AdminAccount,
    body: AdminUpdate,
    account_id: int | None = None,
    *,
    status_only: bool = False,
) -> AdminAccountResponse:
    scope = await load_scope(session, actor.id, lock=True)
    creating = isinstance(body, AdminCreate)
    if isinstance(body, AdminCreate):
        scope.require(request, "system.account.create")
        if not body.username.strip():
            raise HTTPException(422, "请输入账号")
        account = AdminAccount(
            username=body.username.strip(),
            password_hash=hash_password(body.password),
            status=body.status,
            must_change_password=True,
            password_changed_at=china_now(),
        )
        session.add(account)
        try:
            await session.flush()
        except IntegrityError as exc:
            raise BusinessError(409, "ACCOUNT_USERNAME_EXISTS", "管理员账号已存在") from exc
    else:
        scope.require(request, "system.account.status" if status_only else "system.account.update")
        if account_id is None:
            raise HTTPException(404, "账号不存在")
        account = await target(session, scope, account_id)
    fields = {"email", "mobile", "status"}
    before = {} if creating else pick(account, fields)
    if "email" in body.model_fields_set:
        account.email = body.email.strip().casefold() if body.email else None
    if "mobile" in body.model_fields_set:
        account.mobile = body.mobile.strip() if body.mobile else None

    profile = await session.scalar(
        select(AdminProfile).where(AdminProfile.admin_id == account.id).with_for_update()
    )
    old_department = profile.department_id if profile else None
    if "department_id" in body.model_fields_set:
        scope.require(request, "system.department.assign")
        if body.department_id != old_department:
            if body.department_id is not None:
                department = await session.get(Department, body.department_id, with_for_update=True)
                if department is None or department.status != "active":
                    raise HTTPException(422, "请选择启用中的部门")
            if profile is None:
                profile = AdminProfile(admin_id=account.id)
                session.add(profile)
            profile.department_id = body.department_id
    previous = account_roles(scope, account.id)
    changed = False
    if "role_id" in body.model_fields_set:
        if not body.role_id:
            raise HTTPException(422, "必须选择一个角色")
        existing = scope.roles.get(previous[0]) if len(previous) == 1 else None
        if not existing or existing.id != body.role_id:
            if actor.id == account.id:
                raise HTTPException(409, "不能修改自己的角色")
            scope.require(request, "system.role.options")
            role = assignable(scope, body.role_id)
            await session.execute(
                delete(CasbinRule).where(CasbinRule.ptype == "g", CasbinRule.v0 == str(account.id))
            )
            for code in previous:
                scope.members[code].discard(account.id)
            session.add(CasbinRule(ptype="g", v0=str(account.id), v1=role.code))
            scope.members[role.code].add(account.id)
            changed = True

    if body.status is not None and body.status != account.status:
        scope.require(request, "system.account.status")
        if actor.id == account.id:
            raise HTTPException(409, "不能停用自己的账号")
        if body.status == "disabled":
            await departments.protect_leader(session, account.id)
        account.status = body.status
        changed = True
    if not creating and changed:
        await revoke_admin_sessions(session, account)
    operation = (
        "create_admin_account"
        if creating
        else "set_admin_status"
        if status_only
        else "update_admin_account"
    )
    await log_change(
        session,
        request,
        actor,
        operation=operation,
        description=f"保存管理员 {account.username}",
        params={"account_id": account.id},
        body=pick(body, fields | {"role_id", "department_id"}),
        before={} if creating else {**before, "roles": previous, "department_id": old_department},
        after={
            **pick(account, fields),
            "roles": account_roles(scope, account.id),
            "department_id": profile.department_id if profile else None,
        },
        response_status=201 if creating else 200,
    )
    if changed:
        await _bump_policy_revision(session)
    await session.commit()
    if changed:
        await _notify_policy_change(request)
    result = account_response(account, scope)
    if profile and profile.department_id:
        result.department_id = profile.department_id
        result.department_path = departments.label(
            await departments.departments(session), profile.department_id
        )
    return result


@router.post(
    "",
    status_code=201,
    summary="创建管理员并分配角色",
    description="创建管理员并绑定一个可分配的启用角色，可指定部门和账号状态。账号重复时返回 409。",
)
async def create_account(
    body: AdminCreate,
    request: Request,
    session: DBSession,
    actor: Annotated[
        AdminAccount, Depends(require_admin_permission("system.account.create", "管理员账号"))
    ],
) -> AdminAccountResponse:
    return await save_account(session, request, actor, body)


@router.patch(
    "/{account_id}",
    summary="编辑管理员账号",
    description="更新指定管理员的资料、角色或部门。变更角色须有分配权限，不能修改自己的角色。",
)
async def update_account(
    account_id: int,
    body: AdminUpdate,
    request: Request,
    session: DBSession,
    actor: Annotated[
        AdminAccount, Depends(require_admin_permission("system.account.update", "管理员账号"))
    ],
) -> AdminAccountResponse:
    return await save_account(session, request, actor, body, account_id)


@router.patch(
    "/{account_id}/status",
    summary="启用或禁用管理员账号",
    description="软删除指定管理员并撤销其会话。不能删除本人，部门负责人需先完成交接。",
)
async def update_account_status(
    account_id: int,
    body: AdminStatusUpdate,
    request: Request,
    session: DBSession,
    actor: Annotated[
        AdminAccount, Depends(require_admin_permission("system.account.status", "管理员账号"))
    ],
) -> AdminAccountResponse:
    return await save_account(
        session,
        request,
        actor,
        AdminUpdate.model_validate(body.model_dump()),
        account_id,
        status_only=True,
    )


@router.delete(
    "/{account_id}",
    status_code=204,
    summary="删除管理员账号",
    description="启用或停用指定管理员。不能停用本人，停用部门负责人前需先移交或清空负责人。",
)
async def delete_account(
    account_id: int,
    request: Request,
    session: DBSession,
    actor: Annotated[
        AdminAccount, Depends(require_admin_permission("system.account.delete", "管理员账号"))
    ],
) -> None:
    scope = await load_scope(session, actor.id, lock=True)
    scope.require(request, "system.account.delete")
    account = await target(session, scope, account_id)
    if actor.id == account.id:
        raise HTTPException(409, "不能删除自己的账号")
    await departments.protect_leader(session, account.id)
    profile = await session.scalar(
        select(AdminProfile).where(AdminProfile.admin_id == account.id).with_for_update()
    )
    before = {
        "department_id": profile.department_id if profile else None,
        "status": account.status,
        "roles": account_roles(scope, account.id),
    }
    if profile:
        profile.department_id = None
    account.deleted_at = china_now()
    account.status = "disabled"
    await revoke_admin_sessions(session, account)
    await session.execute(
        delete(CasbinRule).where(CasbinRule.ptype == "g", CasbinRule.v0 == str(account.id))
    )
    await _bump_policy_revision(session)
    await log_change(
        session,
        request,
        actor,
        operation="delete_admin_account",
        description=f"删除管理员 {account.username}",
        params={"account_id": account.id},
        before=before,
        after={"department_id": None, "status": account.status, "roles": []},
        response_status=204,
    )
    await session.commit()
    await _notify_policy_change(request)


@router.post(
    "/{account_id}/reset-password",
    status_code=204,
    summary="设置临时密码",
    description="为指定管理员设置临时密码并撤销其已有会话。该管理员下次登录后必须修改密码。",
)
async def reset_password(
    account_id: int,
    body: NewPassword,
    request: Request,
    admin: Annotated[
        AdminAccount,
        Depends(require_admin_permission("system.account.reset_password", "管理员账号")),
    ],
    session: DBSession,
) -> None:
    scope = await load_scope(session, admin.id, lock=True)
    scope.require(request, "system.account.reset_password")
    account = await target(session, scope, account_id)
    account.password_hash = hash_password(body.new_password)
    account.password_changed_at = china_now()
    account.must_change_password = True
    account.failed_login_count = 0
    account.locked_until = None
    await revoke_admin_sessions(session, account)
    add_operation_log(
        session,
        request,
        admin,
        module="admin_account",
        operation="reset_password",
        description="重置临时密码",
        params={"id": account_id},
        response_status=204,
    )
    await session.commit()


@router.delete(
    "/{account_id}/sessions",
    status_code=204,
    summary="撤销账号所有设备会话",
    description="使指定管理员在所有设备上的会话失效，保留账号状态、角色和密码。",
)
async def revoke_sessions(
    account_id: int,
    request: Request,
    admin: Annotated[
        AdminAccount,
        Depends(require_admin_permission("system.account.revoke_sessions", "管理员账号")),
    ],
    session: DBSession,
) -> None:
    scope = await load_scope(session, admin.id, lock=True)
    scope.require(request, "system.account.revoke_sessions")
    account = await target(session, scope, account_id)
    await revoke_admin_sessions(session, account)
    add_operation_log(
        session,
        request,
        admin,
        module="admin_account",
        operation="revoke_sessions",
        description="撤销全部会话",
        params={"id": account_id},
        response_status=204,
    )
    await session.commit()
