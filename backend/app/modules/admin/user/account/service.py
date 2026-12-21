import base64
from contextlib import AbstractAsyncContextManager, nullcontext
from datetime import datetime

from fastapi import HTTPException, Request
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.admin.system.account.models import AdminAccount
from app.modules.admin.system.log.service import add_operation_log
from app.modules.admin.user.account import schemas as schema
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
) -> schema.Page[schema.Summary]:
    stmt = (
        select(Account, Profile)
        .outerjoin(Profile, Profile.user_id == Account.id)
        .where(Account.deleted_at.is_(None))
    )
    if user_id:
        stmt = stmt.where(Account.id == user_id)
    if keyword and (term := keyword.strip()):
        stmt = stmt.where(
            or_(
                *(
                    col.contains(term, autoescape=True)
                    for col in (Account.mobile, Account.email, Profile.nickname)
                )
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
                Identity.user_id.in_([user.id for user, _ in rows])
            )
        ):
            kinds.setdefault(uid, []).append(kind)
    return schema.Page(
        items=[summary(u, p, kinds.get(u.id, [])) for u, p in rows],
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
) -> None:
    add_operation_log(
        session,
        request,
        admin,
        module="user_management",
        operation=operation,
        description=description,
        params={"user_id": uid},
        response_status=status,
    )
    await session.commit()


async def save(
    session: AsyncSession, request: Request, admin: AdminAccount, user: Account, body: schema.Edit
) -> None:
    profile = await avatar.profile_for_update(session, user.id)
    for field, value in body.model_dump(
        include={"nickname", "gender", "birthday", "signature"}, exclude_unset=True
    ).items():
        setattr(profile, field, value)
    context: AbstractAsyncContextManager[None] = nullcontext()
    if "avatar_data" in body.model_fields_set:
        try:
            data = (
                base64.b64decode(body.avatar_data, validate=True)
                if body.avatar_data is not None
                else None
            )
        except ValueError:
            raise HTTPException(422, "头像编码错误") from None
        context = avatar.replace_avatar(session, request, profile, data)
    async with context:
        if isinstance(body, schema.Create):
            await audit(session, request, admin, user.id, "create", "新增客户端用户", 201)
        else:
            await audit(session, request, admin, user.id, "update", "编辑客户端用户资料")
