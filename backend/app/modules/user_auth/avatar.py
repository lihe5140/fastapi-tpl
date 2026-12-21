from collections.abc import AsyncIterator
from contextlib import AbstractAsyncContextManager, asynccontextmanager, nullcontext

from fastapi import HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.time import china_now
from app.modules.files import service as files
from app.modules.files.models import FileReference, StoredFile
from app.modules.files.validation import MB, image_bytes
from app.modules.user_auth.models import UserProfile

PREFIX = "/api/v1/app/profile/avatar/"
MAX_BYTES = 2 * MB


async def profile_for_update(session: AsyncSession, uid: int) -> UserProfile:
    profile = await session.scalar(
        select(UserProfile).where(UserProfile.user_id == uid).with_for_update()
    )
    if profile is None:
        profile = UserProfile(user_id=uid)
        session.add(profile)
    return profile


def avatar_query(uid: int):
    return (
        select(StoredFile)
        .join(FileReference, FileReference.file_id == StoredFile.id)
        .where(
            StoredFile.uploader_type == "user",
            StoredFile.uploader_id == uid,
            StoredFile.category == "avatar",
            StoredFile.status == "active",
            FileReference.business_type == "user_profile",
            FileReference.business_id == uid,
            FileReference.field_name == "avatar",
        )
    )


async def read_avatar(session: AsyncSession, request: Request, uid: int, code: str) -> Response:
    row = await session.scalar(
        avatar_query(uid)
        .join(UserProfile, UserProfile.user_id == FileReference.business_id)
        .where(StoredFile.file_code == code, UserProfile.avatar == PREFIX + code)
    )
    if row is None:
        raise HTTPException(404, "头像不存在")
    return Response(
        await files.read(request.app.state.settings, row),
        media_type="image/webp",
        headers={"Cache-Control": "private, no-store"},
    )


@asynccontextmanager
async def replace_avatar(
    session: AsyncSession, request: Request, profile: UserProfile, data: bytes | None
) -> AsyncIterator[None]:
    uid = profile.user_id
    context: AbstractAsyncContextManager[StoredFile | None] = nullcontext(None)
    if data is not None:
        config = await files.allow(request, session, uid, owner_type="user")
        if len(data) > min(
            MAX_BYTES,
            min(config.file_max_size_mb, config.image_max_size_mb, config.avatar_max_size_mb) * MB,
        ):
            raise HTTPException(413, "头像超过上传限制")
        converted = await run_in_threadpool(image_bytes, data, config.formats, avatar=True)
        context = files.store(
            session,
            request.app.state.settings,
            config.storage_default,
            uid,
            "头像.webp",
            converted,
            "webp",
            "image/webp",
            "avatar",
            owner_type="user",
        )
    async with context as entry:
        previous = await session.scalar(avatar_query(uid).with_for_update())
        if previous:
            ref = await session.scalar(
                select(FileReference)
                .where(
                    FileReference.file_id == previous.id,
                    FileReference.business_type == "user_profile",
                    FileReference.business_id == uid,
                    FileReference.field_name == "avatar",
                )
                .with_for_update()
            )
            if ref:
                await session.delete(ref)
                await session.flush()
                if not await files.referenced(session, previous):
                    previous.status = "deleted"
                    previous.deleted_at = china_now()
        profile.avatar = None
        if entry:
            session.add(
                FileReference(
                    file_id=entry.id,
                    business_type="user_profile",
                    business_id=uid,
                    field_name="avatar",
                )
            )
            profile.avatar = PREFIX + entry.file_code
        yield
