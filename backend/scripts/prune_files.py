"""按保留期限分批清理，默认只预览。"""

import argparse
import asyncio
from datetime import timedelta

from sqlalchemy import and_, select

from app.core.config import get_settings
from app.core.time import china_now
from app.database.session import SessionFactory, engine
from app.infrastructure.storage.factory import resolve
from app.modules.shared.config.registry import UPLOAD, Upload
from app.modules.shared.config.service import effective, overrides
from app.modules.shared.files.models import FileReference, StoredFile
from app.modules.shared.files.service import referenced


async def prune(apply: bool, limit: int) -> None:
    settings = get_settings()
    async with SessionFactory() as session:
        config = Upload.model_validate(
            effective(settings, UPLOAD, await overrides(session, UPLOAD))
        )
        now = china_now()
        eligible = (
            and_(
                StoredFile.status == "deleted",
                StoredFile.deleted_at < now - timedelta(days=config.file_recycle_retention_days),
            )
            | and_(
                StoredFile.status == "temporary",
                StoredFile.created_at < now - timedelta(hours=config.file_temp_retention_hours),
            )
            | StoredFile.status.in_(("failed", "pending_delete"))
        )
        unbound = ~select(FileReference.id).where(FileReference.file_id == StoredFile.id).exists()
        ids = list(
            await session.scalars(
                select(StoredFile.id)
                .where(eligible, unbound)
                .order_by(StoredFile.updated_at, StoredFile.id)
                .limit(limit)
            )
        )
    failures = 0
    for key in ids:
        async with SessionFactory.begin() as session:
            row = await session.scalar(
                select(StoredFile).where(StoredFile.id == key, eligible).with_for_update()
            )
            if not row or await referenced(session, row):
                continue
            print("清理" if apply else "预览", row.file_code, row.status, row.size)
            if not apply:
                continue
            row.status = "pending_delete"
        async with SessionFactory.begin() as session:
            pending = await session.get(StoredFile, key, with_for_update=True)
            if (
                not pending
                or pending.status != "pending_delete"
                or await referenced(session, pending)
            ):
                continue
            try:
                driver = resolve(settings, pending.storage_name, pending.storage_type)
                await asyncio.to_thread(driver.delete, pending.object_key)
            except Exception as exc:
                print("待重试", pending.file_code, type(exc).__name__)
                pending.status = "failed"
                failures += 1
            else:
                await session.delete(pending)
    print("候选数", len(ids), "失败数", failures)
    if failures:
        raise SystemExit(1)


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.limit <= 1000:
        parser.error("limit 必须在 1 到 1000 之间")
    try:
        await prune(args.apply, args.limit)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
