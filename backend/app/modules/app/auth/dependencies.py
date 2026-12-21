from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import select

from app.core.security import decode_access_claims
from app.database.dependencies import DBSession
from app.modules.shared.session.dependencies import bearer_scheme
from app.modules.shared.user.account.models import UserAccount


async def authenticated_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: DBSession,
) -> UserAccount:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        claims = decode_access_claims(request.app.state.settings, credentials.credentials, "user")
        user_id = int(claims["sub"])
    except (KeyError, jwt.InvalidTokenError, ValueError, TypeError):
        raise HTTPException(status_code=401, detail="Invalid access token") from None

    stmt = select(UserAccount).where(
        UserAccount.id == user_id,
        UserAccount.deleted_at.is_(None),
    )
    if request.method not in {"GET", "HEAD"}:
        stmt = stmt.with_for_update()
    account = await session.scalar(stmt)
    if (
        account is None
        or claims.get("session_version") != account.session_version
        or account.status != "active"
    ):
        raise HTTPException(status_code=401, detail="Account unavailable")
    return account


AuthenticatedUser = Annotated[UserAccount, Depends(authenticated_user)]


async def get_current_user(account: AuthenticatedUser) -> UserAccount:
    if account.must_change_password:
        raise HTTPException(403, "请先修改临时密码")
    return account


CurrentUser = Annotated[UserAccount, Depends(get_current_user)]
