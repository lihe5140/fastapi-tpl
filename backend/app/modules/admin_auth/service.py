from datetime import timedelta

from fastapi import HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    verify_password,
)
from app.core.time import china_now
from app.modules.admin_auth.models import AdminAccount
from app.modules.admin_policy.membership import has_active_role
from app.modules.auth_sessions import issue_tokens, revoke_all_sessions
from app.modules.system_config.registry import Security
from app.modules.system_log.service import add_login_log


async def admin_login(
    session: AsyncSession,
    request: Request,
    username: str,
    password: str,
    limits: Security,
) -> dict[str, str | int]:
    now = china_now()
    admin = await session.scalar(
        select(AdminAccount)
        .where(AdminAccount.username == username, AdminAccount.deleted_at.is_(None))
        .with_for_update()
    )
    if admin is None:
        add_login_log(
            session,
            request,
            account_type="admin",
            account_id=None,
            username=username,
            login_type="password",
            event_type="login",
            status="failure",
            fail_reason="invalid_credentials",
        )
        await session.commit()
        raise HTTPException(status_code=401, detail="Invalid username or password")

    if (
        admin.status != "active"
        or (admin.locked_until and admin.locked_until > now)
        or not await has_active_role(session, admin.id)
    ):
        add_login_log(
            session,
            request,
            account_type="admin",
            account_id=admin.id,
            username=username,
            login_type="password",
            event_type="login",
            status="failure",
            fail_reason="account_unavailable",
        )
        await session.commit()
        raise HTTPException(status_code=401, detail="Invalid username or password")

    if not verify_password(password, admin.password_hash):
        admin.failed_login_count += 1
        if admin.failed_login_count >= limits.admin_login_max_failures:
            admin.locked_until = now + timedelta(minutes=limits.admin_login_lock_minutes)
        add_login_log(
            session,
            request,
            account_type="admin",
            account_id=admin.id,
            username=username,
            login_type="password",
            event_type="login",
            status="failure",
            fail_reason="invalid_credentials",
        )
        await session.commit()
        raise HTTPException(status_code=401, detail="Invalid username or password")

    admin.failed_login_count = 0
    admin.locked_until = None
    admin.last_login_at = now
    admin.last_login_ip = request.client.host if request.client else None
    result, _ = await issue_tokens(
        session,
        request,
        account_type="admin",
        account_id=admin.id,
        session_version=admin.session_version,
    )
    add_login_log(
        session,
        request,
        account_type="admin",
        account_id=admin.id,
        username=username,
        login_type="password",
        event_type="login",
        status="success",
    )
    await session.commit()
    return result


async def revoke_admin_sessions(session: AsyncSession, account: AdminAccount) -> None:
    await revoke_all_sessions(session, account)
