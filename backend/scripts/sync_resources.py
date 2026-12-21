"""Synchronize the current deployment's protected API routes."""

import argparse
import asyncio

import redis.asyncio as redis

from app.core.config import get_settings
from app.database.session import SessionFactory, engine
from app.main import app
from app.modules.admin.system.policy.resources import initialize_resources, sync_resources


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--check-only", action="store_true", help="只读检查和预估授权变化")
    args = parser.parse_args()
    try:
        if args.check_only:
            differences: list[str] = []
            async with SessionFactory() as session:
                result = await sync_resources(
                    session,
                    app.state.permission_resources,
                    check_only=True,
                    differences=differences,
                )
            for line in differences:
                print(line)
            print(f"权限检查：{len(app.state.permission_resources)} 个资源，{result}")
            if differences or any(result.model_dump().values()):
                raise SystemExit(1)
            return
        async with redis.from_url(get_settings().redis_url) as client:
            result = await initialize_resources(app, client, check_only=False)
            print(f"资源同步完成：{result}")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
