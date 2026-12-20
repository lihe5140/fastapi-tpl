"""Synchronize the current deployment's protected API routes."""

import asyncio

import redis.asyncio as redis

from app.core.config import get_settings
from app.database.session import engine
from app.main import app
from app.modules.admin_policy.resources import initialize_resources


async def main() -> None:
    try:
        async with redis.from_url(get_settings().redis_url) as client:
            result = await initialize_resources(app, client, check_only=False)
            print(f"资源同步完成：{result}")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
