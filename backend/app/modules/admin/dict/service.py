from fastapi import HTTPException, Request
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.admin.system.account.models import AdminAccount
from app.modules.admin.system.log.service import log_change
from app.modules.shared.dict.models import DictItem, DictType
from app.modules.shared.log.sanitizer import pick


async def parent(session: AsyncSession, type_id: int, *, lock: bool = True) -> DictType:
    row = await session.get(DictType, type_id, with_for_update=lock)
    if not row:
        raise HTTPException(404, "字典类型不存在")
    return row


async def locked_item(session: AsyncSession, item_id: int) -> tuple[DictType, DictItem]:
    type_id = await session.scalar(select(DictItem.dict_type_id).where(DictItem.id == item_id))
    if type_id is None:
        raise HTTPException(404, "字典项不存在")
    group = await parent(session, type_id)
    item = await session.get(DictItem, item_id, with_for_update=True)
    if item is None:
        raise HTTPException(404, "字典项不存在")
    return group, item


def normalize(value: str | int, group: DictType) -> str:
    if group.value_type == "integer":
        if not isinstance(value, int) or abs(value) > 9007199254740991:
            raise HTTPException(422, "请输入安全范围内的整数")
    elif not isinstance(value, str) or not 1 <= len(value) <= 128:
        raise HTTPException(422, "请输入 1 至 128 个字符的键值")
    return str(value)


AUDIT_FIELDS = {
    "code",
    "name",
    "label",
    "value_type",
    "dict_type_id",
    "is_default",
    "sort_order",
    "status",
}


async def persist(
    session: AsyncSession,
    request: Request,
    admin: AdminAccount,
    row: DictType | DictItem,
    action: str,
    body: dict | None = None,
    before: dict | None = None,
) -> None:
    kind = "字典项" if isinstance(row, DictItem) else "字典类型"
    verb = {"delete": "删除", "update": "修改", "create": "新增"}[action]
    if action == "delete":
        if row.is_builtin:
            raise HTTPException(409, "内置数据不能删除")
        if isinstance(row, DictType) and await session.scalar(
            select(DictItem.id).where(DictItem.dict_type_id == row.id).limit(1).with_for_update()
        ):
            raise HTTPException(409, "请先移除该类型下的字典项")
        await session.delete(row)
    else:
        # 所有字典项写入都先锁类型行，保证同组最多一个启用的默认项。
        if isinstance(row, DictItem):
            if row.status != "active":
                row.is_default = False
            if row.is_default:
                stmt = update(DictItem).where(
                    DictItem.dict_type_id == row.dict_type_id, DictItem.is_default.is_(True)
                )
                if row.id:
                    stmt = stmt.where(DictItem.id != row.id)
                await session.execute(stmt.values(is_default=False))
        session.add(row)
    try:
        await session.flush()
        await log_change(
            session,
            request,
            admin,
            module="system_dict",
            body=body,
            before=pick(row, AUDIT_FIELDS) if action == "delete" else before,
            after=pick(row, AUDIT_FIELDS) if action != "delete" else None,
            operation=action,
            description=verb + kind,
            params={
                "id": row.id,
                "type": row.dict_type_id if isinstance(row, DictItem) else row.code,
            },
            response_status={"create": 201, "update": 200, "delete": 204}[action],
        )
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        if not exc.orig or exc.orig.args[:1] != (1062,):
            raise
        raise HTTPException(409, "字典编码或同一类型下的键值已存在") from exc
