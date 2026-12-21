"""停写并备份后，切换已安装数据库的表前缀。默认仅预览。"""

import argparse
import asyncio

from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Connection

from app.core.config import get_settings
from app.database import models as _models  # noqa: F401
from app.database.base import Base, logical_name
from app.database.prefix import rename_sql
from app.database.session import engine


def rename(connection: Connection, target: str, apply: bool) -> None:
    settings = get_settings()
    source = settings.database_table_prefix
    migration = MigrationContext.configure(connection)
    head = ScriptDirectory.from_config(Config("alembic.ini")).get_current_head()
    if not head or migration.get_current_heads() != (head,):
        raise RuntimeError("请先使用当前前缀升级到最新单头版本。")
    if any(not name.startswith(source) for name in Base.metadata.tables):
        raise RuntimeError("检测到未使用当前前缀的扩展表，拒绝部分切换。")
    sql = rename_sql((logical_name(t) for t in Base.metadata.tables), source, target, connection)
    if not sql:
        print("前缀相同，无需修改。")
        return
    if compare_metadata(migration, Base.metadata):
        raise RuntimeError("数据库结构与模型不一致，请先核对 alembic check。")
    print(f"数据库 {settings.database_host}:{settings.database_port}/{settings.database_name}")
    print(sql)
    if not apply:
        print("仅预览，未修改。备份、停写后加 --apply 执行。")
        return
    connection.exec_driver_sql(sql)
    print(f"已改名，请设置 DATABASE_TABLE_PREFIX={target} 后检查并重启所有服务。")


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--to", required=True, help="目标前缀，空字符串表示去除前缀")
    parser.add_argument("--apply", action="store_true", help="执行改名")
    args = parser.parse_args()
    try:
        async with engine.begin() as connection:
            await connection.run_sync(rename, args.to, args.apply)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
