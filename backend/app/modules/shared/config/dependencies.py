from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.rate_limit import check_login_limit
from app.modules.shared.config.registry import SECURITY, Security
from app.modules.shared.config.service import runtime_values


async def enforce_login_rate_limit(
    request: Request, identifier: str, session: AsyncSession
) -> Security:
    settings = Security.model_validate(await runtime_values(request, session, SECURITY))
    await check_login_limit(
        request,
        identifier,
        limit=settings.login_rate_limit,
        window_seconds=settings.login_rate_window_seconds,
    )
    return settings
