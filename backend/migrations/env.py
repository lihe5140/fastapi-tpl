import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import inspect, pool
from sqlalchemy.ext.asyncio import async_engine_from_config

from app.core.config import get_settings
from app.database import models  # noqa: F401
from app.database.base import Base, table_name

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

settings = get_settings()
database_url = settings.database_url.render_as_string(hide_password=False)
config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
    with context.begin_transaction():
        heads = context.get_context().get_current_heads()
        if heads:
            tables = set(inspect(connection).get_table_names())
            if table_name("admin_account") not in tables:
                raise RuntimeError("DATABASE_TABLE_PREFIX 与已安装的数据库不匹配，请恢复原配置。")
            if table_name("user_management") not in tables or any(
                head in {"0002_user_management", "0003_user_labels", "0004_table_prefix"}
                for head in heads
            ):
                raise RuntimeError("旧开发库请先使用 scripts.rebase_dev 核对并切换基线。")
        if settings.database_table_prefix and getattr(config.cmd_opts, "autogenerate", False):
            raise RuntimeError("请在无前缀开发库生成迁移，并用 table_name 包装表名和外键。")
        context.run_migrations()


async def run_migrations_online() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
