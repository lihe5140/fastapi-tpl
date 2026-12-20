import logging
import re
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException
from PIL import Image, ImageOps
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.admin_auth.models import AdminAccount, AdminProfile
from app.modules.admin_auth.schemas import ProfileResponse
from app.modules.admin_policy.models import AdminRole, CasbinRule

logger = logging.getLogger(__name__)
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
        username=admin.username,
        role_name=role or "",
        email=admin.email,
        mobile=admin.mobile,
        real_name=profile.real_name if profile else None,
        avatar=profile.avatar if profile else None,
        position=profile.position if profile else None,
        bio=profile.bio if profile else None,
    )


def store_avatar(directory: Path, data: bytes) -> str:
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "头像大小不能超过 2 MB")
    try:
        with Image.open(BytesIO(data), formats=["JPEG", "PNG", "WEBP"]) as image:
            if max(image.size) > 4096 or getattr(image, "is_animated", False):
                raise HTTPException(422, "请使用不超过 4096 × 4096 像素的静态图片")
            image.load()
            square = ImageOps.fit(ImageOps.exif_transpose(image).convert("RGBA"), (256, 256))
            square.info.clear()
            output = BytesIO()
            square.save(output, "WEBP", quality=88)
    except (OSError, ValueError, Image.DecompressionBombError, SyntaxError) as exc:
        raise HTTPException(422, "请上传有效的 JPG、PNG 或 WebP 图片") from exc
    name = f"{uuid4().hex}.webp"
    directory.mkdir(parents=True, exist_ok=True)
    try:
        (directory / name).write_bytes(output.getvalue())
    except OSError:
        remove_avatar(directory, AVATAR_PREFIX + name)
        raise
    return AVATAR_PREFIX + name


def remove_avatar(directory: Path, url: str | None) -> None:
    if url and re.fullmatch(AVATAR_PREFIX + r"[0-9a-f]{32}\.webp", url):
        try:
            (directory / url.removeprefix(AVATAR_PREFIX)).unlink(missing_ok=True)
        except OSError:
            logger.warning("清理旧头像失败", exc_info=True)
