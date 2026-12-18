import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_access_token
from app.database.dependencies import get_db
from app.modules.admin_auth.models import AdminAccount

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_admin(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: AsyncSession = Depends(get_db),
) -> AdminAccount:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        admin_id = decode_access_token(request.app.state.settings, credentials.credentials, "admin")
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise HTTPException(status_code=401, detail="Invalid access token") from None

    account = await session.scalar(
        select(AdminAccount).where(
            AdminAccount.id == admin_id,
            AdminAccount.deleted_at.is_(None),
        )
    )
    if account is None or account.status != "active":
        raise HTTPException(status_code=401, detail="Account unavailable")
    return account
