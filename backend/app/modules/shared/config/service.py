import json
import logging

from fastapi import Request
from redis.exceptions import RedisError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.shared.config.models import ConfigRevision, ConfigValue
from app.modules.shared.config.registry import MAIL, Group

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
    if group is MAIL:
        return effective(settings, group, await overrides(session, group))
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
