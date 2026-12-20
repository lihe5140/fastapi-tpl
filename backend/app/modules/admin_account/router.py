import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import String, cast, delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.core.time import utcnow
from app.database.dependencies import DBSession
from app.modules.admin_account.schemas import (
    AdminAccountPage,
    AdminAccountResponse,
    AdminCreate,
    AdminStatusUpdate,
)
from app.modules.admin_auth.models import AdminAccount, AdminRefreshToken
from app.modules.admin_auth.schemas import NewPassword
from app.modules.admin_auth.service import revoke_admin_sessions
from app.modules.admin_policy.dependencies import require_admin_permission
from app.modules.admin_policy.models import AdminRole, CasbinRule, PolicyRevision
from app.modules.system_log.service import add_operation_log

router = APIRouter(prefix="/admin/accounts", tags=["管理员账号"])
logger = logging.getLogger(__name__)


async def _bump_policy_revision(session: AsyncSession) -> None:
    revision = await session.scalar(
        select(PolicyRevision).where(PolicyRevision.id == 1).with_for_update()
    )
    if revision is None:
        session.add(PolicyRevision(id=1, version=1))
    else:
        revision.version += 1
    await session.flush()


async def _has_super_admin_role(session: AsyncSession, account_id: int) -> bool:
    return (
        await session.scalar(
            select(CasbinRule.id)
            .where(
                CasbinRule.ptype == "g",
                CasbinRule.v0 == str(account_id),
                CasbinRule.v1 == "super_admin",
            )
            .limit(1)
        )
    ) is not None


async def _ensure_another_super_admin(session: AsyncSession, account_id: int) -> None:
    super_role = await session.scalar(
        select(AdminRole).where(AdminRole.code == "super_admin").with_for_update()
    )
    if super_role is None:
        return
    if not await _has_super_admin_role(session, account_id):
        return
    count = await session.scalar(
        select(func.count(AdminAccount.id))
        .join(CasbinRule, CasbinRule.v0 == cast(AdminAccount.id, String))
        .where(
            CasbinRule.ptype == "g",
            CasbinRule.v1 == "super_admin",
            AdminAccount.id != account_id,
            AdminAccount.status == "active",
            AdminAccount.deleted_at.is_(None),
        )
    )
    if not count:
        raise HTTPException(
            status_code=409, detail="At least one active super administrator is required"
        )


async def _notify_policy_change(request: Request) -> None:
    manager = request.app.state.policy_manager
    await manager.reload()
    try:
        await request.app.state.redis.publish(
            "fastapi-template:policy:changed", str(manager.revision)
        )
    except Exception:
        logger.exception("Could not publish administrator policy-change notification")


@router.get(
    "",
    response_model=AdminAccountPage,
    summary="分页查询管理员账号",
    description="按管理员 ID 倒序返回未删除的账号，包含启用和禁用状态。",
)
async def list_accounts(
    session: DBSession,
    _admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.account.list", "管理员账号"))
    ],
    page: int = Query(default=1, ge=1, description="页码，从 1 开始"),
    page_size: int = Query(default=20, ge=1, le=100, description="每页记录数，范围为 1 到 100"),
) -> AdminAccountPage:
    filters = [AdminAccount.deleted_at.is_(None)]
    total = await session.scalar(select(func.count()).select_from(AdminAccount).where(*filters))
    accounts = (
        await session.scalars(
            select(AdminAccount)
            .where(*filters)
            .order_by(AdminAccount.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    return AdminAccountPage(
        items=[AdminAccountResponse.model_validate(account) for account in accounts],
        total=total or 0,
        page=page,
        page_size=page_size,
    )


@router.post(
    "",
    response_model=AdminAccountResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建管理员账号",
    description="创建新的后台管理员账号；初始密码至少为 8 位。",
)
async def create_account(
    body: AdminCreate,
    request: Request,
    session: DBSession,
    actor: Annotated[
        AdminAccount, Depends(require_admin_permission("system.account.create", "管理员账号"))
    ],
) -> AdminAccountResponse:
    account = AdminAccount(
        username=body.username.strip(),
        password_hash=hash_password(body.password),
        must_change_password=True,
        email=body.email.strip().casefold() if body.email else None,
        mobile=body.mobile.strip() if body.mobile else None,
        status="active",
        password_changed_at=utcnow(),
    )
    session.add(account)
    await session.flush()
    add_operation_log(
        session,
        request,
        actor,
        operation="create_admin_account",
        description=f"Created administrator {account.username}",
        params={"username": account.username},
        response_status=201,
    )
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Username already exists") from None
    await session.refresh(account)
    return AdminAccountResponse.model_validate(account)


@router.patch(
    "/{account_id}/status",
    response_model=AdminAccountResponse,
    summary="启用或禁用管理员账号",
    description=("更新管理员账号状态；禁用账号时会撤销该账号现有的刷新令牌。"),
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
    account = await session.get(AdminAccount, account_id, with_for_update=True)
    if account is None or account.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Administrator not found")
    if body.status == "disabled":
        await _ensure_another_super_admin(session, account.id)
    account.status = body.status
    if body.status == "disabled":
        await revoke_admin_sessions(session, account)
    add_operation_log(
        session,
        request,
        actor,
        operation="set_admin_status",
        description=f"Set administrator {account.username} to {body.status}",
        params={"account_id": account.id, "status": body.status},
    )
    await session.commit()
    await session.refresh(account)
    return AdminAccountResponse.model_validate(account)


@router.delete(
    "/{account_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="删除管理员账号",
    description=("软删除管理员并撤销刷新令牌；不可删除当前账号或唯一的超级管理员。"),
)
async def delete_account(
    account_id: int,
    request: Request,
    session: DBSession,
    actor: Annotated[
        AdminAccount, Depends(require_admin_permission("system.account.delete", "管理员账号"))
    ],
) -> None:
    account = await session.get(AdminAccount, account_id, with_for_update=True)
    if account is None or account.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Administrator not found")
    if account.id == actor.id:
        raise HTTPException(status_code=409, detail="You cannot delete your own account")
    await _ensure_another_super_admin(session, account.id)
    account.deleted_at = utcnow()
    account.status = "disabled"
    await session.execute(
        update(AdminRefreshToken)
        .where(
            AdminRefreshToken.account_id == account.id,
            AdminRefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=utcnow())
    )
    await session.execute(
        delete(CasbinRule).where(CasbinRule.ptype == "g", CasbinRule.v0 == str(account.id))
    )
    await _bump_policy_revision(session)
    add_operation_log(
        session,
        request,
        actor,
        operation="delete_admin_account",
        description=f"Deleted administrator {account.username}",
        params={"account_id": account.id},
        response_status=204,
    )
    await session.commit()
    await _notify_policy_change(request)


async def _session_target(
    session: AsyncSession, actor: AdminAccount, account_id: int
) -> AdminAccount:
    account = await session.get(
        AdminAccount, account_id, with_for_update=True, populate_existing=True
    )
    if account is None or account.deleted_at is not None:
        raise HTTPException(status_code=404, detail="管理员账号不存在")
    if await _has_super_admin_role(session, account_id) and not await _has_super_admin_role(
        session, actor.id
    ):
        raise HTTPException(status_code=403, detail="只有超级管理员可以管理此账号的会话")
    return account


@router.post("/{account_id}/reset-password", status_code=204, summary="设置临时密码")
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
    account = await _session_target(session, admin, account_id)
    account.password_hash = hash_password(body.new_password)
    account.password_changed_at = utcnow()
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


@router.delete("/{account_id}/sessions", status_code=204, summary="撤销账号所有设备会话")
async def revoke_sessions(
    account_id: int,
    request: Request,
    admin: Annotated[
        AdminAccount,
        Depends(require_admin_permission("system.account.revoke_sessions", "管理员账号")),
    ],
    session: DBSession,
) -> None:
    account = await _session_target(session, admin, account_id)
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
