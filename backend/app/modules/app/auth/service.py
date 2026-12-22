from fastapi import HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import BusinessError
from app.core.security import (
    verify_password,
)
from app.core.time import china_now
from app.modules.app.auth.session import POLICY
from app.modules.shared.log.service import add_login_log
from app.modules.shared.session.service import issue_tokens
from app.modules.shared.user.account.models import UserAccount, UserAuthIdentity
from app.modules.shared.user.account.service import create_user


async def register_user(
    session: AsyncSession,
    request: Request,
    *,
    identity_type: str,
    identifier: str,
    password: str,
) -> dict[str, str | int]:
    user = await create_user(session, identity_type, identifier, password)
    normalized = identifier
    result, _ = await issue_tokens(
        session,
        request,
        policy=POLICY,
        account_id=user.id,
        session_version=user.session_version,
    )
    result["must_change_password"] = user.must_change_password
    await add_login_log(
        session,
        request,
        account_type="user",
        account_id=user.id,
        username=normalized,
        login_type=identity_type,
        event_type="register",
        status="success",
    )
    await session.commit()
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
    match = (
        UserAuthIdentity.identity_type == identity_type,
        UserAuthIdentity.identifier == normalized,
    )
    uid = await session.scalar(select(UserAuthIdentity.user_id).where(*match))
    user = await session.get(UserAccount, uid, with_for_update=True) if uid else None
    identity = (
        await session.scalar(
            select(UserAuthIdentity)
            .where(*match, UserAuthIdentity.user_id == uid)
            .with_for_update()
        )
        if user
        else None
    )
    valid = (
        identity is not None
        and identity.credential_hash is not None
        and verify_password(password, identity.credential_hash)
        and user is not None
        and user.status == "active"
        and user.deleted_at is None
    )
    if not valid or user is None:
        await add_login_log(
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
    result, _ = await issue_tokens(
        session,
        request,
        policy=POLICY,
        account_id=user.id,
        session_version=user.session_version,
    )
    result["must_change_password"] = user.must_change_password
    await add_login_log(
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


async def rename_user(session: AsyncSession, user: UserAccount, username: str) -> None:
    # authenticated_user 对写请求已在同一事务中锁定账号行。
    if user.username == username:
        return
    if user.username_changed_at is not None:
        raise BusinessError(409, "USERNAME_CHANGE_LIMIT", "用户名只能修改一次")
    user.username = username
    user.username_changed_at = china_now()
    try:
        await session.flush()
    except IntegrityError as exc:
        await session.rollback()
        if (
            exc.orig
            and exc.orig.args[:1] == (1062,)
            and "uq_user_account_username" in str(exc.orig)
        ):
            raise BusinessError(409, "USERNAME_TAKEN", "用户名已存在") from exc
        raise
