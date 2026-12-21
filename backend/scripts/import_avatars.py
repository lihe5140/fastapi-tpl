"""复制旧头像并保留原文件与 URL。"""

import argparse
import asyncio
import hashlib
import re

from sqlalchemy import select

from app.core.config import get_settings
from app.database.session import SessionFactory, engine
from app.modules.admin.system.account.models import AdminProfile
from app.modules.admin.system.auth.profile import AVATAR_PREFIX
from app.modules.shared.config.registry import UPLOAD
from app.modules.shared.config.service import effective, overrides
from app.modules.shared.files.models import FileReference, StoredFile
from app.modules.shared.files.service import read, store
from app.modules.shared.files.validation import validate


async def migrate(apply: bool) -> None:
    settings = get_settings()
    async with SessionFactory() as session:
        ids = list(
            await session.scalars(
                select(AdminProfile.admin_id).where(AdminProfile.avatar.is_not(None))
            )
        )
        target = effective(settings, UPLOAD, await overrides(session, UPLOAD))["storage_default"]
    for admin_id in ids:
        async with SessionFactory() as session:
            profile = await session.scalar(
                select(AdminProfile).where(AdminProfile.admin_id == admin_id).with_for_update()
            )
            match = re.fullmatch(
                AVATAR_PREFIX + r"([a-f0-9]{32})\.webp", profile.avatar or "" if profile else ""
            )
            if not match:
                print("跳过非标准地址", admin_id)
                continue
            code = match[1]
            if await session.scalar(select(StoredFile.id).where(StoredFile.file_code == code)):
                print("已登记", admin_id)
                continue
            path = settings.avatar_dir / (code + ".webp")
            if not path.is_file() or path.is_symlink():
                print("缺失或无效", admin_id)
                continue
            data = await asyncio.to_thread(path.read_bytes)
            await asyncio.to_thread(validate, data, "webp")
            print("复制" if apply else "预览", admin_id, len(data))
            if apply:
                async with store(
                    session,
                    settings,
                    target,
                    admin_id,
                    "头像.webp",
                    data,
                    "webp",
                    "image/webp",
                    "avatar",
                    code,
                    owner_type="admin",
                ) as entry:
                    if hashlib.sha256(await read(settings, entry)).hexdigest() != entry.sha256:
                        raise ValueError("头像校验失败")
                    session.add(
                        FileReference(
                            file_id=entry.id,
                            business_type="admin_profile",
                            business_id=admin_id,
                            field_name="avatar",
                        )
                    )
                    await session.commit()


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    try:
        await migrate(parser.parse_args().apply)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
