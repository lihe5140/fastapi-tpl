"""Preview or apply the configured audit retention period. Run once per scheduled job."""

import argparse
import asyncio
import json
from datetime import timedelta

from sqlalchemy import delete, func, select

from app.core.config import get_settings
from app.core.time import china_now
from app.database.session import SessionFactory, engine
from app.modules.shared.config.registry import LOG
from app.modules.shared.config.service import effective, overrides
from app.modules.shared.log.models import LoginLog, OperationLog


async def prune(apply: bool) -> None:
    now = china_now()
    cutoffs = {}
    counts = {}
    try:
        async with SessionFactory.begin() as session:
            config = effective(get_settings(), LOG, await overrides(session, LOG))
            for model, key in [
                (LoginLog, "login_retention_days"),
                (OperationLog, "operation_retention_days"),
            ]:
                cutoff = now - timedelta(days=config[key])
                cutoffs[model.__tablename__] = cutoff.isoformat()
                expired = model.created_at < cutoff
                if apply:
                    result = await session.execute(delete(model).where(expired))
                    counts[model.__tablename__] = result.rowcount
                else:
                    counts[model.__tablename__] = await session.scalar(
                        select(func.count()).select_from(model).where(expired)
                    )
        print(json.dumps({"applied": apply, "cutoffs_china_time": cutoffs, "rows": counts}))
    finally:
        await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    asyncio.run(prune(parser.parse_args().apply))
