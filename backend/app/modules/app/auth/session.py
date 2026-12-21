from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.shared.session.service import Owner, SessionPolicy
from app.modules.shared.user.account.models import UserAccount, UserRefreshToken


async def lock_owner(session: AsyncSession, owner_id: int) -> Owner | None:
    owner = await session.get(UserAccount, owner_id, with_for_update=True)
    if owner is None or owner.status != "active" or owner.deleted_at is not None:
        return None
    return Owner(owner.session_version, owner.must_change_password)


POLICY = SessionPolicy(
    account_type="user",
    token_model=UserRefreshToken,
    lifetime=lambda settings: (
        settings.user_access_token_minutes * 60,
        settings.user_refresh_token_days,
    ),
    lock_owner=lock_owner,
)
