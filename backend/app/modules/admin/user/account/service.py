from datetime import datetime

from fastapi import HTTPException, Request
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.admin.system.account.models import AdminAccount
from app.modules.admin.system.log.service import log_change
from app.modules.admin.user.account import schemas as schema
from app.modules.admin.user.account.models import UserManagement
from app.modules.shared.user.account import avatar
from app.modules.shared.user.account.masking import mask
from app.modules.shared.user.account.models import UserAccount as Account
from app.modules.shared.user.account.models import UserAuthIdentity as Identity
from app.modules.shared.user.account.models import UserProfile as Profile


async def account(session: AsyncSession, uid: int, *, lock: bool = False) -> Account:
    user = await session.get(Account, uid, with_for_update=lock)
    if not user or user.deleted_at:
        raise HTTPException(404, "用户不存在")
    return user


def summary(user: Account, profile: Profile | None, kinds: list[str]) -> schema.Summary:
    url = None
    if profile and profile.avatar and profile.avatar.startswith(avatar.PREFIX):
        code = profile.avatar.removeprefix(avatar.PREFIX)
        if len(code) == 32 and code.isalnum():
            url = f"/api/v1/admin/users/{user.id}/avatar/{code}"
    return schema.Summary(
        id=user.id,
        username=user.username,
        nickname=profile.nickname if profile else None,
        gender=profile.gender if profile else None,
        avatar=url,
        mobile=mask(user.mobile) if user.mobile else None,
        email=mask(user.email) if user.email else None,
        identity_types=sorted(set(kinds)),
        status=user.status,
        registered_at=user.registered_at,
        last_login_at=user.last_login_at,
    )


async def search(
    session: AsyncSession,
    page: int,
    page_size: int,
    user_id: int | None,
    keyword: str | None,
    identity_type: str | None,
    status: str | None,
    registered_start: datetime | None,
    registered_end: datetime | None,
    login_start: datetime | None,
    login_end: datetime | None,
    request: Request,
    admin: AdminAccount,
    admin_creation_enabled: bool,
) -> schema.UserPage:
    stmt = (
        select(Account, Profile, UserManagement.remark)
        .outerjoin(UserManagement, UserManagement.user_id == Account.id)
        .outerjoin(Profile, Profile.user_id == Account.id)
        .where(Account.deleted_at.is_(None))
    )
    if user_id:
        stmt = stmt.where(Account.id == user_id)
    if keyword and (term := keyword.strip()):
        stmt = stmt.where(
            or_(
                Account.username.contains(term, autoescape=True),
                Profile.nickname.contains(term, autoescape=True),
                Account.mobile == term,
                Account.email == term.casefold(),
            )
        )
    if identity_type:
        stmt = stmt.where(
            select(Identity.id)
            .where(Identity.user_id == Account.id, Identity.identity_type == identity_type)
            .exists()
        )
    if status:
        stmt = stmt.where(Account.status == status)
    for col, start, end in [
        (Account.registered_at, registered_start, registered_end),
        (Account.last_login_at, login_start, login_end),
    ]:
        if start and end and start > end:
            raise HTTPException(422, "起始时间不能晚于结束时间")
        if start:
            stmt = stmt.where(col >= start)
        if end:
            stmt = stmt.where(col <= end)
    total = await session.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = (
        await session.execute(
            stmt.order_by(Account.id.desc()).offset((page - 1) * page_size).limit(page_size)
        )
    ).all()
    kinds: dict[int, list[str]] = {}
    if rows:
        for uid, kind in await session.execute(
            select(Identity.user_id, Identity.identity_type).where(
                Identity.user_id.in_([user.id for user, _, _ in rows])
            )
        ):
            kinds.setdefault(uid, []).append(kind)
    items = []
    for user, profile, remark in rows:
        item = schema.ListItem(**summary(user, profile, kinds.get(user.id, [])).model_dump())
        if request.app.state.policy_manager.enforce(
            str(admin.id), f"{request.url.path}/{user.id}/management", "GET"
        ):
            item.remark = remark
        items.append(item)
    return schema.UserPage(
        admin_creation_enabled=admin_creation_enabled,
        items=items,
        total=total or 0,
        page=page,
        page_size=page_size,
    )


async def audit(
    session: AsyncSession,
    request: Request,
    admin: AdminAccount,
    uid: int,
    operation: str,
    description: str,
    status: int = 204,
    *,
    body: dict | None = None,
    before: dict | None = None,
    after: dict | None = None,
) -> None:
    await log_change(
        session,
        request,
        admin,
        module="user_management",
        body=body,
        before=before,
        after=after,
        operation=operation,
        description=description,
        params={"user_id": uid},
        response_status=status,
    )
    await session.commit()


async def management_for_update(session: AsyncSession, uid: int, actor: int) -> UserManagement:
    # 调用方先锁定用户行，串行化第一次写入和并发状态变更。
    info = await session.get(UserManagement, uid, with_for_update=True)
    if info is None:
        info = UserManagement(user_id=uid)
        session.add(info)
    info.updated_by = actor
    return info
