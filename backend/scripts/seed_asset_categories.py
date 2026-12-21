"""仅在资产分类字典不存在时初始化，不覆盖企业维护的选项。"""

import asyncio

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.database.session import SessionFactory, engine
from app.modules.shared.dict.models import DictItem, DictType


async def seed_asset_categories(session: AsyncSession) -> None:
    if get_settings().assets_enabled and not await session.scalar(
        select(DictType.id).where(DictType.code == "asset_category")
    ):
        group = DictType(
            code="asset_category",
            name="资产分类",
            value_type="string",
            sort_order=0,
            status="active",
            remark="资产示例分类",
        )
        session.add(group)
        await session.flush()
        for i, (label, value) in enumerate(
            [("办公设备", "office"), ("电子设备", "electronics"), ("其他", "other")]
        ):
            session.add(
                DictItem(
                    dict_type_id=group.id,
                    label=label,
                    value=value,
                    status="active",
                    sort_order=i,
                    remark="",
                    color="",
                    icon="",
                    is_default=False,
                )
            )


async def main() -> None:
    try:
        async with SessionFactory.begin() as session:
            await seed_asset_categories(session)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
