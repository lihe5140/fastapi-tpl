import json
import logging

from fastapi import HTTPException, Request
from pydantic import ValidationError
from redis.exceptions import RedisError
from sqlalchemy import select
from sqlalchemy.dialects.mysql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.config import Settings
from app.core.time import china_now
from app.infrastructure.storage.factory import instances
from app.modules.admin_auth.models import AdminAccount
from app.modules.system_config.models import ConfigHistory, ConfigRevision, ConfigValue
from app.modules.system_config.registry import Group
from app.modules.system_config.schemas import GroupDetail, Revision, SaveGroup
from app.modules.system_log.service import add_operation_log

logger = logging.getLogger(__name__)


async def overrides(session: AsyncSession, group: Group, *, lock: bool = False) -> dict:
    query = select(ConfigValue).where(ConfigValue.group_code == group.code)
    rows = await session.scalars(query.with_for_update() if lock else query)
    return {r.config_key.split(".", 1)[1]: r.config_value for r in rows}


def effective(settings: Settings, group: Group, stored: dict) -> dict:
    locked = group.locked(settings)
    values = group.defaults(settings)
    values.update(
        {k: v for k, v in stored.items() if k not in locked and k in group.model.model_fields}
    )
    return group.model.model_validate(values).model_dump()


async def version(session: AsyncSession, group: Group) -> int:
    return (
        await session.scalar(
            select(ConfigRevision.version).where(ConfigRevision.group_code == group.code)
        )
        or 0
    )


async def runtime_values(request: Request, session: AsyncSession, group: Group) -> dict:
    # 不缓存环境默认值。数据库版本变化后所有实例自动使用新键，旧键由 TTL 回收。
    settings = request.app.state.settings
    revision = await version(session, group)
    if revision == 0:
        return group.defaults(settings)
    cache = request.app.state.redis
    key = f"tpl:settings:{settings.database_name}:{group.code}:{revision}"
    try:
        cached = await cache.get(key)
        if cached:
            values = json.loads(cached)
            if isinstance(values, dict):
                return effective(settings, group, values)
    except (RedisError, ValueError):
        logger.warning("配置缓存读取失败，回源数据库", exc_info=True)
    stored = await overrides(session, group)
    result = effective(settings, group, stored)
    try:
        await cache.set(key, json.dumps(stored), ex=300)
    except RedisError:
        logger.warning("配置缓存更新失败", exc_info=True)
    return result


def detail(settings: Settings, group: Group, stored: dict, revision: int) -> GroupDetail:
    fields = group.model.model_json_schema()["properties"]
    if group.code == "upload":
        fields["storage_default"]["enum"] = list(instances(settings))
    return GroupDetail(
        code=group.code,
        label=group.label,
        revision=revision,
        fields=fields,
        values=effective(settings, group, stored),
        locked=sorted(group.locked(settings)),
        overridden=sorted(stored.keys() & group.model.model_fields.keys() - group.locked(settings)),
    )


async def save(
    session: AsyncSession,
    request: Request,
    admin: AdminAccount,
    group: Group,
    body: Revision,
) -> GroupDetail:
    settings = request.app.state.settings
    locked = group.locked(settings)
    changes = body.values if isinstance(body, SaveGroup) else {}
    if changes.keys() & locked:
        raise HTTPException(403, "配置由部署环境锁定")
    if changes.keys() - group.model.model_fields.keys():
        raise HTTPException(422, "包含未注册的配置项")
    # 首次保存时也需串行化。锁定后读取最新覆盖值，避免读取鉴权时建立的旧快照。
    stmt = insert(ConfigRevision).values(group_code=group.code, version=0)
    await session.execute(stmt.on_duplicate_key_update(group_code=stmt.inserted.group_code))
    row = await session.get(ConfigRevision, group.code, with_for_update=True)
    assert row is not None
    if row.version != body.revision:
        raise HTTPException(409, "配置已被其他管理员修改，请重新加载后再保存")
    stored = await overrides(session, group, lock=True)
    before = effective(settings, group, stored)
    defaults = group.defaults(settings)
    reset = not isinstance(body, SaveGroup)
    try:
        after = group.model.model_validate(defaults if reset else before | changes).model_dump()
    except ValidationError as exc:
        field = exc.errors()[0]["loc"][0]
        raise HTTPException(422, f"请检查配置项 {field} 的类型或取值范围") from exc
    if group.code == "upload" and after["storage_default"] not in instances(settings):
        raise HTTPException(422, "存储实例未配置")
    if group.code == "upload" and after["storage_default"] != before["storage_default"]:
        target = instances(settings)[after["storage_default"]]
        if not await run_in_threadpool(target.health_check):
            raise HTTPException(503, "目标存储不可写，未切换默认实例")
    names = (stored.keys() & defaults.keys() - locked) if reset else changes.keys()
    changed = sorted(k for k in names if before[k] != after[k] or (reset and k in stored))
    if not changed:
        return detail(settings, group, stored, row.version)
    for name in changed:
        key = f"{group.code}.{name}"
        item = await session.get(ConfigValue, key, with_for_update=True)
        if reset or after[name] == defaults[name]:
            stored.pop(name, None)
            if item:
                await session.delete(item)
        else:
            if item is None:
                item = ConfigValue(config_key=key, group_code=group.code)
                session.add(item)
            item.config_value = stored[name] = after[name]
            item.updated_at = china_now()
            item.updated_by = admin.id
    row.version += 1
    op = "reset" if reset else "update"
    session.add(
        ConfigHistory(
            group_code=group.code,
            revision=row.version,
            operation=op,
            before_value={k: before[k] for k in changed},
            after_value={k: after[k] for k in changed},
            operator_id=admin.id,
            operator_name=admin.username,
        )
    )
    add_operation_log(
        session,
        request,
        admin,
        module="system_config",
        operation=f"config_{op}",
        description=("恢复默认" if reset else "更新") + group.label,
        params={"group": group.code, "revision": row.version, "fields": changed},
    )
    result = detail(settings, group, stored, row.version)
    await session.commit()
    return result
