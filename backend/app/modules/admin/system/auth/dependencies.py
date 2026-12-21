from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import select

from app.core.security import decode_access_claims
from app.database.dependencies import DBSession
from app.modules.admin.system.account.models import AdminAccount
from app.modules.admin.system.policy.membership import has_active_role
from app.modules.shared.session.dependencies import bearer_scheme


async def get_current_admin(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: DBSession,
) -> AdminAccount:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        claims = decode_access_claims(request.app.state.settings, credentials.credentials, "admin")
        admin_id = int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise HTTPException(status_code=401, detail="Invalid access token") from None

    account = await session.scalar(
        select(AdminAccount).where(
            AdminAccount.id == admin_id,
            AdminAccount.deleted_at.is_(None),
        )
    )
    if (
        account is None
        or account.status != "active"
        or not await has_active_role(session, account.id)
    ):
        raise HTTPException(status_code=401, detail="Account unavailable")
    if claims.get("session_version", 0) != account.session_version:
        raise HTTPException(status_code=401, detail="会话已撤销，请重新登录")
    if account.must_change_password and request.url.path not in {
        "/api/v1/admin/auth/password",
        "/api/v1/admin/auth/me",
        "/api/v1/admin/auth/logout",
    }:
        raise HTTPException(status_code=403, detail="请先修改临时密码")
    return account


CurrentAdmin = Annotated[AdminAccount, Depends(get_current_admin)]
