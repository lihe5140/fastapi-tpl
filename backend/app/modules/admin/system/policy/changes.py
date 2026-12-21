import logging

from fastapi import Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.admin.system.policy.models import PolicyRevision

logger = logging.getLogger(__name__)


async def _bump_policy_revision(session: AsyncSession) -> None:
    revision = await session.scalar(
        select(PolicyRevision).where(PolicyRevision.id == 1).with_for_update()
    )
    if revision is None:
        session.add(PolicyRevision(id=1, version=1))
    else:
        revision.version += 1
    await session.flush()


async def _notify_policy_change(request: Request) -> None:
    manager = request.app.state.policy_manager
    await manager.reload()
    await publish_revision(request.app.state.redis, manager.revision)


async def publish_revision(redis, revision: int) -> None:
    try:
        await redis.publish("fastapi-template:policy:changed", str(revision))
    except Exception:
        # Workers reconcile against policy_revision in MySQL every five seconds.
        logger.exception("Could not publish policy-change notification")
