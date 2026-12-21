import asyncio
import time
from collections import Counter
from pathlib import Path

import casbin
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.modules.admin.system.policy.models import CasbinRule, PolicyRevision
from app.modules.admin.system.role.models import AdminRole


class PolicyManager:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession], model_path: Path) -> None:
        self.session_factory = session_factory
        self.model_path = model_path
        self.enforcer: casbin.Enforcer | None = None
        self.revision = -1

    async def reload(self) -> None:
        async with self.session_factory() as session:
            rows = (await session.scalars(select(CasbinRule).order_by(CasbinRule.id))).all()
            active = set(
                await session.scalars(select(AdminRole.code).where(AdminRole.status == "active"))
            )
            bindings = Counter(r.v0 for r in rows if r.ptype == "g")
            revision = await session.get(PolicyRevision, 1)
            current_revision = revision.version if revision else 0

        enforcer = casbin.Enforcer(str(self.model_path), enable_log=False)
        for row in rows:
            values = [row.v0, row.v1, row.v2, row.v3, row.v4, row.v5]
            while values and values[-1] == "":
                values.pop()
            if row.ptype == "p":
                enforcer.add_policy(*values)
            elif row.ptype == "g":
                if row.v1 in active and bindings[row.v0] == 1:
                    enforcer.add_grouping_policy(*values)
            else:
                raise ValueError(f"Unsupported Casbin policy type: {row.ptype}")
        self.enforcer = enforcer
        self.revision = current_revision

    async def sync_loop(self, redis) -> None:
        channel = "fastapi-template:policy:changed"
        while True:
            try:
                async with redis.pubsub() as pubsub:
                    await pubsub.subscribe(channel)
                    last_check = 0.0
                    while True:
                        message = await pubsub.get_message(
                            ignore_subscribe_messages=True,
                            timeout=1.0,
                        )
                        now = time.monotonic()
                        if message or now - last_check >= 5.0:
                            await self._reload_if_changed()
                            last_check = now
            except asyncio.CancelledError:
                raise
            except Exception:
                await asyncio.sleep(2)

    async def _reload_if_changed(self) -> None:
        async with self.session_factory() as session:
            revision = await session.get(PolicyRevision, 1)
            latest = revision.version if revision else 0
        if self.enforcer is None or latest != self.revision:
            await self.reload()

    def enforce(self, subject: str, path: str, method: str) -> bool:
        if self.enforcer is None:
            return False
        return bool(self.enforcer.enforce(subject, path, method.upper()))
