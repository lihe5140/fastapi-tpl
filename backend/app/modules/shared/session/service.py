from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import timedelta
from typing import Literal, Protocol
from uuid import uuid4

from fastapi import HTTPException, Request
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_refresh_token,
)
from app.core.time import china_now
from app.modules.shared.log.service import add_login_log
from app.modules.shared.session.models import RefreshRecord


class VersionedAccount(Protocol):
    @property
    def id(self) -> int: ...

    session_version: int


@dataclass(frozen=True)
class Owner:
    session_version: int
    must_change_password: bool = False


@dataclass(frozen=True)
class SessionPolicy:
    account_type: Literal["admin", "user"]
    token_model: type[RefreshRecord]
    lifetime: Callable[[Settings], tuple[int, int]]
    lock_owner: Callable[[AsyncSession, int], Awaitable[Owner | None]]


async def issue_tokens(
    session: AsyncSession,
    request: Request,
    *,
    policy: SessionPolicy,
    account_id: int,
    token_family: str | None = None,
    session_version: int = 0,
) -> tuple[dict[str, str | int], RefreshRecord]:
    access_seconds, refresh_days = policy.lifetime(request.app.state.settings)
    raw_refresh = create_refresh_token()
    token_model = policy.token_model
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
                request.app.state.settings, policy.account_type, account_id, session_version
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
    policy: SessionPolicy,
) -> dict[str, str | int]:
    token_model = policy.token_model
    token_hash = hash_refresh_token(raw_token)
    # Lock the account before its tokens, in the same order as revocation.
    owner_id = await session.scalar(
        select(token_model.account_id).where(token_model.token_hash == token_hash)
    )
    account = await policy.lock_owner(session, owner_id) if owner_id is not None else None
    current: RefreshRecord | None = await session.scalar(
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
        await add_login_log(
            session,
            request,
            account_type=policy.account_type,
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

    if account is None:
        await session.execute(
            update(token_model)
            .where(token_model.token_family == current.token_family)
            .values(revoked_at=now)
        )
        await session.commit()
        raise HTTPException(status_code=401, detail="Account unavailable")

    if account.must_change_password:
        raise HTTPException(403, "请先修改临时密码")
    current.revoked_at = now
    result, replacement = await issue_tokens(
        session,
        request,
        policy=policy,
        account_id=current.account_id,
        token_family=current.token_family,
        session_version=account.session_version,
    )
    current.replaced_by_id = replacement.id
    await add_login_log(
        session,
        request,
        account_type=policy.account_type,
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
    policy: SessionPolicy,
    account_id: int,
    username: str,
) -> None:
    token_model = policy.token_model
    row: RefreshRecord | None = await session.scalar(
        select(token_model)
        .where(token_model.token_hash == hash_refresh_token(raw_token))
        .with_for_update()
    )
    if row and row.account_id == account_id and row.revoked_at is None:
        row.revoked_at = china_now()
        await add_login_log(
            session,
            request,
            account_type=policy.account_type,
            account_id=account_id,
            username=username,
            login_type="refresh_token",
            event_type="logout",
            status="success",
        )
    await session.commit()


async def revoke_all_sessions(
    session: AsyncSession, account: VersionedAccount, model: type[RefreshRecord]
) -> None:
    """Caller holds the account lock and commits with the audit record."""
    account.session_version += 1
    await session.execute(
        update(model)
        .where(model.account_id == account.id, model.revoked_at.is_(None))
        .values(revoked_at=china_now())
    )
