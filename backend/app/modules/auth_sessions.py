from datetime import timedelta
from typing import Literal
from uuid import uuid4

from fastapi import HTTPException, Request
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_refresh_token,
)
from app.core.time import china_now
from app.modules.admin_auth.models import AdminAccount, AdminRefreshToken
from app.modules.admin_policy.membership import has_active_role
from app.modules.system_log.service import add_login_log
from app.modules.user_auth.models import UserAccount, UserRefreshToken


def _token_lifetime(request: Request, account_type: str) -> tuple[int, int]:
    settings = request.app.state.settings
    if account_type == "admin":
        return settings.admin_access_token_minutes * 60, settings.admin_refresh_token_days
    return settings.user_access_token_minutes * 60, settings.user_refresh_token_days


async def issue_tokens(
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


async def rotate_refresh_token(
    session: AsyncSession,
    request: Request,
    raw_token: str,
    account_type: Literal["admin", "user"],
) -> dict[str, str | int]:
    token_model = AdminRefreshToken if account_type == "admin" else UserRefreshToken
    token_hash = hash_refresh_token(raw_token)
    # Lock the account before its tokens, in the same order as revocation.
    owner_id = await session.scalar(
        select(token_model.account_id).where(token_model.token_hash == token_hash)
    )
    account: AdminAccount | UserAccount | None = None
    if owner_id is not None:
        if account_type == "admin":
            account = await session.get(AdminAccount, owner_id, with_for_update=True)
        else:
            account = await session.get(UserAccount, owner_id, with_for_update=True)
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

    if isinstance(account, UserAccount) and account.must_change_password:
        raise HTTPException(403, "请先修改临时密码")
    current.revoked_at = now
    result, replacement = await issue_tokens(
        session,
        request,
        account_type=account_type,
        account_id=current.account_id,
        token_family=current.token_family,
        session_version=account.session_version,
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


async def revoke_all_sessions(session: AsyncSession, account: AdminAccount | UserAccount) -> None:
    """Caller holds the account lock and commits with the audit record."""
    model = AdminRefreshToken if isinstance(account, AdminAccount) else UserRefreshToken
    account.session_version += 1
    await session.execute(
        update(model)
        .where(model.account_id == account.id, model.revoked_at.is_(None))
        .values(revoked_at=china_now())
    )
