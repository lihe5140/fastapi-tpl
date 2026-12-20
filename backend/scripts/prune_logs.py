"""Preview or apply the configured audit retention period. Run once per scheduled job."""

import argparse
import asyncio
import json
from datetime import timedelta

from sqlalchemy import delete, func, select

from app.core.config import get_settings
from app.core.time import china_now
from app.database.session import SessionFactory, engine
from app.modules.system_log.models import LoginLog, OperationLog


async def prune(apply: bool) -> None:
    cutoff = china_now() - timedelta(days=get_settings().audit_retention_days)
    counts = {}
    try:
        async with SessionFactory.begin() as session:
            for model in (LoginLog, OperationLog):
                expired = model.created_at < cutoff
                if apply:
                    result = await session.execute(delete(model).where(expired))
                    counts[model.__tablename__] = result.rowcount
                else:
                    counts[model.__tablename__] = await session.scalar(
                        select(func.count()).select_from(model).where(expired)
                    )
        print(json.dumps({"applied": apply, "cutoff_utc": cutoff.isoformat(), "rows": counts}))
    finally:
        await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    asyncio.run(prune(parser.parse_args().apply))
