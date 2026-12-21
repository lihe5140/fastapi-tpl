from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.shared.dict.models import DictItem, DictType
from app.modules.shared.dict.schemas import ItemRead, Option


def read_item(item: DictItem, group: DictType) -> ItemRead:
    result = ItemRead.model_validate(item)
    if group.value_type == "integer":
        result.value = int(item.value)
    return result


async def options(session: AsyncSession, codes: list[str]) -> dict[str, list[Option]]:
    result: dict[str, list[Option]] = {code: [] for code in codes}
    rows = await session.execute(
        select(DictType, DictItem)
        .join(DictItem)
        .where(DictType.code.in_(codes), DictType.status == "active", DictItem.status == "active")
        .order_by(DictItem.sort_order, DictItem.id)
    )
    for group, item in rows:
        opt = Option.model_validate(item)
        if group.value_type == "integer":
            opt.value = int(item.value)
        result[group.code].append(opt)
    return result
