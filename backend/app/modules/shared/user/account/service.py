from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    hash_password,
    verify_password,
)
from app.core.time import china_now
from app.modules.shared.session.service import revoke_all_sessions
from app.modules.shared.user.account.models import UserAccount, UserAuthIdentity, UserRefreshToken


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
    await revoke_user_sessions(session, user)


async def revoke_user_sessions(session: AsyncSession, user: UserAccount) -> None:
    await revoke_all_sessions(session, user, UserRefreshToken)
