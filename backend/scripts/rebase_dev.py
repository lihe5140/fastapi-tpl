"""核对未发布开发库的结构，仅将旧末版的 Alembic 记录切换到首版基线。"""

import argparse
import asyncio

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Connection, MetaData, inspect, text

from app.core.config import get_settings
from app.database import models as _models  # noqa: F401
from app.database.base import Base
from app.database.session import engine

SOURCE = "0014_developer"
TARGET = "0001_initial"


def rebase(connection: Connection, apply: bool) -> None:
    if not inspect(connection).has_table("alembic_version"):
        raise RuntimeError("未找到迁移记录。空库请使用 ./run.sh init。")
    context = MigrationContext.configure(connection, opts={"compare_server_default": True})
    heads = context.get_current_heads()
    if heads not in ((SOURCE,), (TARGET,)):
        raise RuntimeError(f"仅支持 {SOURCE} 单头开发库，当前为 {heads}。请先用旧代码升级。")
    # 旧的首条迁移同样叫 0001_initial，不能只看版本号。
    # 只比较 0001 对应的表。后续新表必须由 upgrade head 创建。
    baseline = MetaData()
    for table in Base.metadata.sorted_tables:
        if table.name != "user_management":
            table.to_metadata(baseline)
    changes = compare_metadata(context, baseline)
    if changes:
        raise RuntimeError(f"数据库结构与当前模型不一致，拒绝切换。差异数：{len(changes)}")
    if heads == (TARGET,):
        print(f"结构已核对，当前为 {TARGET}，无需切换。")
    elif not apply:
        print(f"结构已核对，预计切换 {SOURCE} → {TARGET}。未写入。")
    else:
        result = connection.execute(
            text("UPDATE alembic_version SET version_num=:target WHERE version_num=:source"),
            {"source": SOURCE, "target": TARGET},
        )
        if result.rowcount != 1 or context.get_current_heads() != (TARGET,):
            raise RuntimeError("迁移记录已变化，取消切换。")
        print(f"已核对并切换 {SOURCE} → {TARGET}。")


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="备份后执行切换，默认仅检查")
    args = parser.parse_args()
    if get_settings().environment != "dev":
        raise SystemExit("仅支持开发环境。")
    try:
        async with engine.begin() as connection:
            await connection.run_sync(rebase, args.apply)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
