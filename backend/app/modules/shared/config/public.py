from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.shared.config.registry import BASIC, Basic
from app.modules.shared.config.service import runtime_values

PUBLIC_FIELDS = frozenset(Basic.model_fields)


async def read_public_settings(request: Request, session: AsyncSession) -> Basic:
    values = await runtime_values(request, session, BASIC)
    return Basic.model_validate({key: values[key] for key in PUBLIC_FIELDS if key in values})
