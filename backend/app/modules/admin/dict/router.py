from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy import select

from app.database.dependencies import DBSession
from app.modules.admin.dict import service
from app.modules.admin.system.account.models import AdminAccount
from app.modules.admin.system.policy.dependencies import require_admin_permission
from app.modules.shared.dict import schemas as s
from app.modules.shared.dict.models import DictItem, DictType
from app.modules.shared.dict.service import options, read_item

router = APIRouter()


@router.get(
    "/dict-types",
    summary="查询字典类型",
    description="按排序值和 ID 返回全部字典类型，含停用类型，供后台维护使用。",
)
async def types(
    session: DBSession,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("dict.types", "数据字典"))],
) -> list[s.TypeRead]:
    rows = await session.scalars(select(DictType).order_by(DictType.sort_order, DictType.id))
    return [s.TypeRead.model_validate(row) for row in rows]


@router.get(
    "/dict-types/{type_id}/items",
    summary="查询字典项",
    description=(
        "按字典类型 ID 查询全部字典项，含停用项，按排序值和 ID 排列。类型不存在时返回 404。"
    ),
)
async def items(
    type_id: int,
    session: DBSession,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("dict.items", "数据字典"))],
) -> list[s.ItemRead]:
    group = await service.parent(session, type_id, lock=False)
    rows = await session.scalars(
        select(DictItem)
        .where(DictItem.dict_type_id == type_id)
        .order_by(DictItem.sort_order, DictItem.id)
    )
    return [read_item(row, group) for row in rows]


@router.get(
    "/dictionaries/{code}",
    summary="获取业务字典选项",
    description="按编码读取启用的业务选项。类型不存在、已停用或没有启用项时返回空数组。",
)
async def lookup(
    code: s.Code,
    session: DBSession,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("dict.options", "数据字典"))],
) -> list[s.Option]:
    return (await options(session, [code]))[code]


@router.post(
    "/dictionaries/batch",
    summary="批量获取业务字典选项",
    description="提交字典编码列表，返回按编码分组的启用选项。没有可用选项的编码对应空数组。",
)
async def batch(
    body: s.Batch,
    session: DBSession,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("dict.batch", "数据字典"))],
) -> dict[str, list[s.Option]]:
    return await options(session, body.codes)


@router.post(
    "/dict-types",
    summary="新增字典类型",
    status_code=201,
    description="指定唯一编码、名称及字符串或整数值类型。编码重复时返回 409。",
)
async def create_type(
    body: s.TypeCreate,
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("dict.type.create", "数据字典"))
    ],
) -> s.TypeRead:
    row = DictType(**body.model_dump())
    await service.persist(
        session, request, admin, row, "create", service.pick(body, service.AUDIT_FIELDS)
    )
    return s.TypeRead.model_validate(row)


@router.patch(
    "/dict-types/{type_id}",
    summary="编辑字典类型",
    description="按 ID 修改名称、状态、排序值或备注。字典编码和值类型创建后不可修改。",
)
async def update_type(
    type_id: int,
    body: s.TypePatch,
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("dict.type.update", "数据字典"))
    ],
) -> s.TypeRead:
    row = await service.parent(session, type_id)
    before = service.pick(row, service.AUDIT_FIELDS)
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    await service.persist(
        session, request, admin, row, "update", service.pick(body, service.AUDIT_FIELDS), before
    )
    return s.TypeRead.model_validate(row)


@router.delete(
    "/dict-types/{type_id}",
    summary="删除字典类型",
    status_code=204,
    description="仅允许删除没有字典项的非内置类型。内置类型或仍有字典项时返回 409。",
)
async def delete_type(
    type_id: int,
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("dict.type.delete", "数据字典"))
    ],
) -> None:
    row = await service.parent(session, type_id)
    await service.persist(session, request, admin, row, "delete")


@router.post(
    "/dict-items",
    summary="新增字典项",
    status_code=201,
    description=(
        "在指定类型下添加选项，实际值必须符合字典值类型且在组内唯一。设置新默认项会取消原默认项。"
    ),
)
async def create_item(
    body: s.ItemCreate,
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("dict.item.create", "数据字典"))
    ],
) -> s.ItemRead:
    group = await service.parent(session, body.dict_type_id)
    row = DictItem(**body.model_dump(exclude={"value"}), value=service.normalize(body.value, group))
    await service.persist(
        session, request, admin, row, "create", service.pick(body, service.AUDIT_FIELDS)
    )
    return read_item(row, group)


@router.patch(
    "/dict-items/{item_id}",
    summary="编辑字典项",
    description="修改显示名称、样式、排序或默认状态等属性，保留实际值。停用选项会取消其默认标记。",
)
async def update_item(
    item_id: int,
    body: s.ItemPatch,
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("dict.item.update", "数据字典"))
    ],
) -> s.ItemRead:
    group, row = await service.locked_item(session, item_id)
    before = service.pick(row, service.AUDIT_FIELDS)
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    await service.persist(
        session, request, admin, row, "update", service.pick(body, service.AUDIT_FIELDS), before
    )
    return read_item(row, group)


@router.delete(
    "/dict-items/{item_id}",
    summary="删除字典项",
    status_code=204,
    description="按 ID 删除非内置字典项。内置项返回 409，字典项不存在时返回 404。",
)
async def delete_item(
    item_id: int,
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("dict.item.delete", "数据字典"))
    ],
) -> None:
    group, row = await service.locked_item(session, item_id)
    await service.persist(session, request, admin, row, "delete")
