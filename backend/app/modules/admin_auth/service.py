from datetime import timedelta
from typing import Literal
from uuid import uuid4

from fastapi import HTTPException, Request
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.core.time import china_now
from app.modules.admin_auth.models import AdminAccount, AdminRefreshToken
from app.modules.admin_policy.membership import has_active_role
from app.modules.system_config.registry import Security
from app.modules.system_log.service import add_login_log
from app.modules.user_auth.models import UserAccount, UserAuthIdentity, UserRefreshToken


def _token_lifetime(request: Request, account_type: str) -> tuple[int, int]:
    settings = request.app.state.settings
    if account_type == "admin":
        return settings.admin_access_token_minutes * 60, settings.admin_refresh_token_days
    return settings.user_access_token_minutes * 60, settings.user_refresh_token_days


async def _issue_tokens(
    session: AsyncSession,
    request: Request,
    *,
    account_type: Literal["admin", "user"],
    account_id: int,
    token_family: str | None = None,
    session_version: int = 0,
) -> tuple[dict[str, str | int], AdminRefreshToken | UserRefreshToken]:
    access_seconds, refresh_days = _token_lifetime(request, account_type)
    raw_refresh = create_refresh_token()
    token_model = AdminRefreshToken if account_type == "admin" else UserRefreshToken
    refresh_row = token_model(
        account_id=account_id,
        token_hash=hash_refresh_token(raw_refresh),
        token_family=token_family or str(uuid4()),
        expires_at=china_now() + timedelta(days=refresh_days),
        created_ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent", "")[:512] or None,
    )
    session.add(refresh_row)
    await session.flush()
    return (
        {
            "access_token": create_access_token(
                request.app.state.settings, account_type, account_id, session_version
            ),
            "refresh_token": raw_refresh,
            "token_type": "bearer",
            "expires_in": access_seconds,
        },
        refresh_row,
    )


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
    result, _ = await _issue_tokens(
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


async def register_user(
    session: AsyncSession,
    request: Request,
    *,
    identity_type: str,
    identifier: str,
    password: str,
) -> dict[str, str | int]:
    normalized = identifier.strip().casefold() if identity_type == "email" else identifier.strip()
    existing = await session.scalar(
        select(UserAuthIdentity).where(
            UserAuthIdentity.identity_type == identity_type,
            UserAuthIdentity.identifier == normalized,
        )
    )
    if existing:
        raise HTTPException(status_code=409, detail="Identity is already registered")

    user = UserAccount(
        email=normalized if identity_type == "email" else None,
        mobile=normalized if identity_type == "mobile" else None,
    )
    session.add(user)
    await session.flush()
    session.add(
        UserAuthIdentity(
            user_id=user.id,
            identity_type=identity_type,
            identifier=normalized,
            credential_hash=hash_password(password),
            provider="local",
        )
    )
    result, _ = await _issue_tokens(session, request, account_type="user", account_id=user.id)
    add_login_log(
        session,
        request,
        account_type="user",
        account_id=user.id,
        username=normalized,
        login_type=identity_type,
        event_type="register",
        status="success",
    )
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Identity is already registered") from None
    return result


async def user_login(
    session: AsyncSession,
    request: Request,
    identifier: str,
    password: str,
) -> dict[str, str | int]:
    normalized = identifier.strip()
    if "@" in normalized:
        normalized = normalized.casefold()
        identity_type = "email"
    else:
        identity_type = "mobile"
    identity = await session.scalar(
        select(UserAuthIdentity).where(
            UserAuthIdentity.identity_type == identity_type,
            UserAuthIdentity.identifier == normalized,
        )
    )
    user = await session.get(UserAccount, identity.user_id) if identity else None
    valid = (
        identity is not None
        and identity.credential_hash is not None
        and verify_password(password, identity.credential_hash)
        and user is not None
        and user.status == "active"
        and user.deleted_at is None
    )
    if not valid or user is None:
        add_login_log(
            session,
            request,
            account_type="user",
            account_id=user.id if user else None,
            username=normalized,
            login_type=identity_type,
            event_type="login",
            status="failure",
            fail_reason="invalid_credentials",
        )
        await session.commit()
        raise HTTPException(status_code=401, detail="Invalid identifier or password")

    user.last_login_at = china_now()
    user.last_login_ip = request.client.host if request.client else None
    result, _ = await _issue_tokens(session, request, account_type="user", account_id=user.id)
    add_login_log(
        session,
        request,
        account_type="user",
        account_id=user.id,
        username=normalized,
        login_type=identity_type,
        event_type="login",
        status="success",
    )
    await session.commit()
    return result


async def rotate_refresh_token(
    session: AsyncSession,
    request: Request,
    raw_token: str,
    account_type: Literal["admin", "user"],
) -> dict[str, str | int]:
    token_model = AdminRefreshToken if account_type == "admin" else UserRefreshToken
    token_hash = hash_refresh_token(raw_token)
    locked_admin = None
    # Serialize administrator refresh and revocation in account-then-token order.
    if account_type == "admin":
        owner_id = await session.scalar(
            select(AdminRefreshToken.account_id).where(AdminRefreshToken.token_hash == token_hash)
        )
        if owner_id is not None:
            locked_admin = await session.get(AdminAccount, owner_id, with_for_update=True)
    current: AdminRefreshToken | UserRefreshToken | None = await session.scalar(
        select(token_model).where(token_model.token_hash == token_hash).with_for_update()
    )
    if current is None:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    now = china_now()
    if current.revoked_at is not None:
        await session.execute(
            update(token_model)
            .where(
                token_model.token_family == current.token_family,
                token_model.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )
        add_login_log(
            session,
            request,
            account_type=account_type,
            account_id=current.account_id,
            username=str(current.account_id),
            login_type="refresh_token",
            event_type="replay_detected",
            status="failure",
            fail_reason="refresh_token_reuse",
        )
        await session.commit()
        raise HTTPException(status_code=401, detail="Refresh token reuse detected")

    if current.expires_at <= now:
        current.revoked_at = now
        await session.commit()
        raise HTTPException(status_code=401, detail="Refresh token expired")

    account = (
        locked_admin
        if account_type == "admin"
        else await session.get(UserAccount, current.account_id)
    )
    if (
        account is None
        or account.status != "active"
        or account.deleted_at is not None
        or (isinstance(account, AdminAccount) and not await has_active_role(session, account.id))
    ):
        await session.execute(
            update(token_model)
            .where(token_model.token_family == current.token_family)
            .values(revoked_at=now)
        )
        await session.commit()
        raise HTTPException(status_code=401, detail="Account unavailable")

    current.revoked_at = now
    result, replacement = await _issue_tokens(
        session,
        request,
        account_type=account_type,
        account_id=current.account_id,
        token_family=current.token_family,
        session_version=account.session_version if isinstance(account, AdminAccount) else 0,
    )
    current.replaced_by_id = replacement.id
    add_login_log(
        session,
        request,
        account_type=account_type,
        account_id=current.account_id,
        username=str(current.account_id),
        login_type="refresh_token",
        event_type="refresh",
        status="success",
    )
    await session.commit()
    return result


async def revoke_refresh_token(
    session: AsyncSession,
    request: Request,
    raw_token: str,
    account_type: Literal["admin", "user"],
    account_id: int,
    username: str,
) -> None:
    token_model = AdminRefreshToken if account_type == "admin" else UserRefreshToken
    row: AdminRefreshToken | UserRefreshToken | None = await session.scalar(
        select(token_model)
        .where(token_model.token_hash == hash_refresh_token(raw_token))
        .with_for_update()
    )
    if row and row.account_id == account_id and row.revoked_at is None:
        row.revoked_at = china_now()
        add_login_log(
            session,
            request,
            account_type=account_type,
            account_id=account_id,
            username=username,
            login_type="refresh_token",
            event_type="logout",
            status="success",
        )
    await session.commit()


async def revoke_admin_sessions(session: AsyncSession, account: AdminAccount) -> None:
    """Caller holds the account lock and commits with the audit record."""
    account.session_version += 1
    await session.execute(
        update(AdminRefreshToken)
        .where(AdminRefreshToken.account_id == account.id, AdminRefreshToken.revoked_at.is_(None))
        .values(revoked_at=china_now())
    )
