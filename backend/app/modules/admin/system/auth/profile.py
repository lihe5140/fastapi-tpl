from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.admin.system.account.models import AdminAccount, AdminProfile
from app.modules.admin.system.auth.schemas import ProfileResponse
from app.modules.admin.system.department import service as departments
from app.modules.admin.system.policy.models import CasbinRule
from app.modules.admin.system.role.models import AdminRole

AVATAR_PREFIX = "/api/v1/admin/auth/avatar/"
MAX_BYTES = 2 * 1024 * 1024


async def get_profile(session: AsyncSession, admin_id: int) -> AdminProfile | None:
    return await session.scalar(select(AdminProfile).where(AdminProfile.admin_id == admin_id))


async def editable_profile(session: AsyncSession, admin: AdminAccount) -> AdminProfile:
    # 先锁账号，避免首次保存资料和上传头像同时创建两条资料记录。
    await session.refresh(admin, with_for_update=True)
    if admin.deleted_at or admin.status != "active" or admin.must_change_password:
        raise HTTPException(403, "当前账号不可修改资料")
    profile = await session.scalar(
        select(AdminProfile).where(AdminProfile.admin_id == admin.id).with_for_update()
    )
    if profile is None:
        profile = AdminProfile(admin_id=admin.id)
        session.add(profile)
    return profile


async def profile_response(
    session: AsyncSession, admin: AdminAccount, profile: AdminProfile | None
) -> ProfileResponse:
    role = await session.scalar(
        select(AdminRole.name)
        .join(CasbinRule, CasbinRule.v1 == AdminRole.code)
        .where(CasbinRule.ptype == "g", CasbinRule.v0 == str(admin.id))
    )
    return ProfileResponse(
        department_path=departments.label(
            await departments.departments(session), profile.department_id
        )
        if profile and profile.department_id
        else None,
        username=admin.username,
        role_name=role or "",
        email=admin.email,
        mobile=admin.mobile,
        real_name=profile.real_name if profile else None,
        avatar=profile.avatar if profile else None,
        position=profile.position if profile else None,
        bio=profile.bio if profile else None,
    )
