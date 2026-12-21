from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.admin.system.policy.models import CasbinRule
from app.modules.admin.system.role.models import AdminRole


async def has_active_role(session: AsyncSession, account_id: int) -> bool:
    statuses = (
        await session.scalars(
            select(AdminRole.status)
            .join(CasbinRule, CasbinRule.v1 == AdminRole.code)
            .where(CasbinRule.ptype == "g", CasbinRule.v0 == str(account_id))
            .limit(2)
        )
    ).all()
    return list(statuses) == ["active"]
