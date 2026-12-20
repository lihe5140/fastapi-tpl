from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import select

from app.core.security import decode_access_token
from app.database.dependencies import DBSession
from app.modules.admin_auth.dependencies import bearer_scheme
from app.modules.user_auth.models import UserAccount


async def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: DBSession,
) -> UserAccount:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        user_id = decode_access_token(request.app.state.settings, credentials.credentials, "user")
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise HTTPException(status_code=401, detail="Invalid access token") from None

    account = await session.scalar(
        select(UserAccount).where(
            UserAccount.id == user_id,
            UserAccount.deleted_at.is_(None),
        )
    )
    if account is None or account.status != "active":
        raise HTTPException(status_code=401, detail="Account unavailable")
    return account


CurrentUser = Annotated[UserAccount, Depends(get_current_user)]
