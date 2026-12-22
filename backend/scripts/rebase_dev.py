"""核对未发布开发库的结构，将支持的旧开发链切换到首版基线。"""

import argparse
import asyncio

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Connection, inspect, text

from app.core.config import get_settings
from app.database import models as _models  # noqa: F401
from app.database.base import Base, table_name
from app.database.session import engine

TARGET = "0001_initial"
SOURCE = "0004_operation_audit"


def rebase(connection: Connection, apply: bool) -> None:
    if not inspect(connection).has_table("alembic_version"):
        raise RuntimeError("未找到迁移记录。空库请使用 ./run.sh init。")

    # 只核对合并时的基线。后续用户名列和唯一约束由 0002 负责。
    def include_object(obj, name, kind, reflected, compare_to):
        return not (
            not reflected
            and compare_to is None
            and (kind, name)
            in {
                ("column", "username_changed_at"),
                ("column", "username"),
                ("unique_constraint", "uq_user_account_username"),
            }
            and obj.table.name == table_name("user_account")
        )

    context = MigrationContext.configure(
        connection, opts={"compare_server_default": True, "include_object": include_object}
    )
    heads = context.get_current_heads()
    if len(heads) != 1 or heads[0] not in {SOURCE, TARGET}:
        raise RuntimeError(f"不支持的开发库版本 {heads}，请先在合并前的代码上升级至 {SOURCE}。")
    source = heads[0]
    # 旧链也有同名 0001，不能仅依据版本号判断表结构。
    changes = compare_metadata(context, Base.metadata)
    if changes:
        raise RuntimeError(
            f"数据库结构与当前模型不一致，拒绝切换。差异数：{len(changes)}。"
            f"核对表前缀和企业扩展，旧库请先在合并前的代码上升级至 {SOURCE}。"
        )
    if source == TARGET:
        print(f"结构已核对，当前为 {TARGET}，无需切换。")
        return
    if not apply:
        print(f"结构已核对，预计切换 {source} → {TARGET}。未写入。")
        return
    result = connection.execute(
        text("UPDATE alembic_version SET version_num=:target WHERE version_num=:source"),
        {"source": source, "target": TARGET},
    )
    if result.rowcount != 1 or context.get_current_heads() != (TARGET,):
        raise RuntimeError("迁移记录已变化，取消切换。")
    print(f"已核对并切换 {source} → {TARGET}。")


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
