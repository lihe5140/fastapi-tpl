"""核对未发布开发库的结构，将支持的旧开发链切换到首版基线。"""

import argparse
import asyncio

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import BigInteger, Column, Connection, MetaData, String, Table, inspect, text

from app.core.config import get_settings
from app.database import models as _models  # noqa: F401
from app.database.base import Base, table_name
from app.database.session import engine

TARGET = "0001_initial"
SOURCES = {"0014_developer", "0002_user_management", "0003_user_labels", "0004_table_prefix"}
PRE_MANAGEMENT = {"0014_developer", TARGET}


def rebase(connection: Connection, apply: bool) -> None:
    inspector = inspect(connection)
    if not inspector.has_table("alembic_version"):
        raise RuntimeError("未找到迁移记录。空库请使用 ./run.sh init。")

    # 旧链只对齐到 0001，操作审计列及索引由 0004 添加。
    def include_object(obj, name, kind, reflected, compare_to):
        return not (
            not reflected
            and compare_to is None
            and kind in {"column", "index"}
            and obj.table.name == table_name("sys_operation_log")
            and name
            in {
                "business_id",
                "request_id",
                "request_body",
                "changes",
                "ix_operation_module_business",
                "ix_operation_request_id",
            }
        )

    context = MigrationContext.configure(
        connection, opts={"compare_server_default": True, "include_object": include_object}
    )
    heads = context.get_current_heads()
    if len(heads) != 1 or heads[0] not in SOURCES | {TARGET}:
        raise RuntimeError(f"不支持的开发库版本 {heads}，请先核对旧迁移链。")
    source = heads[0]
    management = Base.metadata.tables[table_name("user_management")]
    missing = not inspector.has_table(management.name)
    if missing and source not in PRE_MANAGEMENT:
        raise RuntimeError("旧库缺少应有的用户管理表，拒绝切换。")

    # 不能仅依赖修订号。同名 0001 在不同历史链上可能对应不同的表结构。
    baseline = MetaData(naming_convention=Base.metadata.naming_convention)
    for table in Base.metadata.sorted_tables:
        if missing and table is management:
            continue
        if table.name == table_name("asset"):
            # 旧链只对齐到 0001。新增的资产字段由 0002 负责。
            Table(
                table.name,
                baseline,
                Column("id", BigInteger, primary_key=True, comment="资产 ID"),
                Column("name", String(100), nullable=False, comment="资产名称"),
                comment="企业资产登记",
            )
        else:
            table.to_metadata(baseline)
    old_comments = False
    if source == "0002_user_management":
        previous = baseline.tables[management.name]
        if inspector.get_table_comment(management.name)["text"] == "客户端用户内部管理信息":
            previous.comment = "客户端用户内部管理信息"
            old_comments = True
        for column in inspector.get_columns(management.name):
            if column["name"] == "user_id" and column.get("comment") == "客户端用户 ID":
                previous.c.user_id.comment = "客户端用户 ID"
                old_comments = True
    changes = compare_metadata(context, baseline)
    if changes:
        raise RuntimeError(f"数据库结构与当前模型不一致，拒绝切换。差异数：{len(changes)}")
    if source == TARGET and not missing:
        print(f"结构已核对，当前为 {TARGET}，无需切换。")
        return
    if missing:
        print(f"需补建 {management.name}。")
    if old_comments:
        print("需更新用户管理表的旧注释。")
    if not apply:
        print(f"结构已核对，预计切换 {source} → {TARGET}。未写入。")
        return

    if missing:
        management.create(connection)
    if old_comments:
        connection.exec_driver_sql(f"ALTER TABLE `{management.name}` COMMENT = '用户内部管理信息'")
        connection.exec_driver_sql(
            f"ALTER TABLE `{management.name}` MODIFY user_id BIGINT NOT NULL COMMENT '用户 ID'"
        )
    if missing or source == "0002_user_management":
        menu = table_name("admin_menu")
        connection.exec_driver_sql(f"""
            UPDATE `{menu}` AS child JOIN `{menu}` AS parent ON parent.id = child.parent_id
            SET child.name = '用户管理'
            WHERE child.code = 'users.accounts' AND child.name = '客户端用户'
              AND child.path = '/users/accounts' AND child.menu_type = 'menu'
              AND parent.code = 'users'
        """)
    if missing:
        management.to_metadata(baseline)
    if old_comments:
        previous.comment = management.comment
        previous.c.user_id.comment = management.c.user_id.comment
    if compare_metadata(context, baseline):
        raise RuntimeError("复核失败，拒绝写入版本记录。")
    if source != TARGET:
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
