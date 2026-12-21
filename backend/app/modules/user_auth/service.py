from fastapi import HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    hash_password,
    verify_password,
)
from app.core.time import china_now
from app.modules.auth_sessions import issue_tokens, revoke_all_sessions
from app.modules.system_log.service import add_login_log
from app.modules.user_auth.models import UserAccount, UserAuthIdentity


async def create_user(
    session: AsyncSession,
    identity_type: str,
    identifier: str,
    password: str,
    *,
    status: str = "active",
    temporary: bool = False,
) -> UserAccount:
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
        status=status,
        must_change_password=temporary,
        password_changed_at=china_now(),
        email=normalized if identity_type == "email" else None,
        mobile=normalized if identity_type == "mobile" else None,
    )
    session.add(user)
    try:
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
        await session.flush()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(409, "登录身份已注册") from None
    return user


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
        account_type="user",
        account_id=user.id,
        session_version=user.session_version,
    )
    result["must_change_password"] = user.must_change_password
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
    result, _ = await issue_tokens(
        session,
        request,
        account_type="user",
        account_id=user.id,
        session_version=user.session_version,
    )
    result["must_change_password"] = user.must_change_password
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


async def change_password(
    session: AsyncSession, user: UserAccount, password: str, current: str | None = None
) -> None:
    identities = (
        await session.scalars(
            select(UserAuthIdentity)
            .where(
                UserAuthIdentity.user_id == user.id,
                UserAuthIdentity.identity_type.in_(["email", "mobile"]),
                (UserAuthIdentity.provider == "local") | UserAuthIdentity.provider.is_(None),
            )
            .with_for_update()
        )
    ).all()
    if not identities:
        raise HTTPException(409, "没有本地登录身份")
    if current is not None:
        if not any(
            row.credential_hash and verify_password(current, row.credential_hash)
            for row in identities
        ):
            raise HTTPException(400, "当前密码错误")
        if password == current:
            raise HTTPException(400, "新密码不能与当前密码相同")
    hashed = hash_password(password)
    for row in identities:
        row.credential_hash = hashed
    user.password_changed_at = china_now()
    user.must_change_password = current is None
    await revoke_all_sessions(session, user)
