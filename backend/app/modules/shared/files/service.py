import hashlib
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from time import time
from uuid import uuid4

from fastapi import HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.config import Settings
from app.core.time import china_now
from app.infrastructure.storage.factory import resolve
from app.modules.shared.config.registry import UPLOAD, Upload
from app.modules.shared.config.service import runtime_values
from app.modules.shared.files.models import FileReference, StoredFile

logger = logging.getLogger(__name__)


async def limits(request: Request, session: AsyncSession) -> Upload:
    return Upload.model_validate(await runtime_values(request, session, UPLOAD))


async def allow(
    request: Request, session: AsyncSession, owner_id: int, *, owner_type: str
) -> Upload:
    config = await limits(request, session)
    if not config.enabled:
        raise HTTPException(403, "已关闭文件上传")
    db = request.app.state.settings.database_name
    key = f"tpl:upload:{db}:{owner_type}:{owner_id}:{int(time()) // 60}"
    async with request.app.state.redis.pipeline() as pipe:
        count, _ = await pipe.incr(key).expire(key, 120).execute()
    if count > 60:
        raise HTTPException(429, "上传过于频繁，请稍后重试")
    return config


@asynccontextmanager
async def store(
    session: AsyncSession,
    settings: Settings,
    storage_name: str,
    owner_id: int,
    name: str,
    data: bytes,
    ext: str,
    mime: str,
    category: str,
    code: str | None = None,
    *,
    owner_type: str,
) -> AsyncIterator[StoredFile]:
    code = code or uuid4().hex
    driver = resolve(settings, storage_name)
    key = f"{category}/{china_now():%Y%m}/{code}.{ext}"
    entry = StoredFile(
        file_code=code,
        original_name=name,
        object_key=key,
        storage_name=storage_name,
        storage_type=driver.kind,
        extension=ext,
        mime_type=mime,
        size=len(data),
        sha256=hashlib.sha256(data).hexdigest(),
        category=category,
        uploader_type=owner_type,
        uploader_id=owner_id,
        status="active",
    )
    try:
        await run_in_threadpool(driver.put, key, data)
    except OSError as exc:
        raise HTTPException(503, "存储写入失败，请检查空间或目录权限") from exc
    try:
        session.add(entry)
        await session.flush()
        yield entry
    except BaseException:
        try:
            await run_in_threadpool(driver.delete, key)
        except OSError:
            logger.exception("文件回滚清理失败 %s", code)
        raise


async def read(settings: Settings, row: StoredFile) -> bytes:
    driver = resolve(settings, row.storage_name, row.storage_type)
    try:
        return await run_in_threadpool(driver.read, row.object_key)
    except FileNotFoundError as exc:
        raise HTTPException(404, "文件内容不存在") from exc
    except OSError as exc:
        raise HTTPException(503, "存储读取失败") from exc


def owned(owner_id: int, status: str = "active", *, owner_type: str):
    return (
        StoredFile.uploader_type == owner_type,
        StoredFile.uploader_id == owner_id,
        StoredFile.status == status,
    )


async def find(
    session: AsyncSession,
    owner_id: int,
    code: str,
    status: str = "active",
    lock: bool = False,
    *,
    owner_type: str,
) -> StoredFile:
    stmt = select(StoredFile).where(
        *owned(owner_id, status, owner_type=owner_type), StoredFile.file_code == code
    )
    row = await session.scalar(stmt.with_for_update() if lock else stmt)
    if not row:
        raise HTTPException(404, "文件不存在或无权访问")
    return row


async def referenced(session: AsyncSession, row: StoredFile) -> bool:
    return bool(
        await session.scalar(
            select(FileReference.id)
            .where(FileReference.file_id == row.id)
            .limit(1)
            .with_for_update()
        )
    )
