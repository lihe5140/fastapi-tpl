from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.admin.system.account.models import AdminAccount
from app.modules.admin.system.auth.models import AdminRefreshToken
from app.modules.admin.system.policy.membership import has_active_role
from app.modules.shared.session.service import Owner, SessionPolicy


async def lock_owner(session: AsyncSession, owner_id: int) -> Owner | None:
    owner = await session.get(AdminAccount, owner_id, with_for_update=True)
    if (
        owner is None
        or owner.status != "active"
        or owner.deleted_at is not None
        or not await has_active_role(session, owner.id)
    ):
        return None
    return Owner(owner.session_version)


POLICY = SessionPolicy(
    account_type="admin",
    token_model=AdminRefreshToken,
    lifetime=lambda settings: (
        settings.admin_access_token_minutes * 60,
        settings.admin_refresh_token_days,
    ),
    lock_owner=lock_owner,
)
