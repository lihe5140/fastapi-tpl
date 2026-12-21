from collections.abc import Callable
from typing import Any

from sqlalchemy import MetaData, Table
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings


def table_name(logical_name: str) -> str:
    """模型和迁移共用的物理表名。前缀在进程启动时确定。"""
    name = get_settings().database_table_prefix + logical_name
    if len(name) > 64:
        raise ValueError(f"MySQL 表名超过 64 个字符：{name}")
    return name


def logical_name(physical_name: str) -> str:
    return physical_name.removeprefix(get_settings().database_table_prefix)


# 改表名时 MySQL 保留显式索引和约束名。始终按逻辑名生成，避免外键名重复拼接前缀。
NAMING_CONVENTION: dict[str, str | Callable[[Any, Table], str]] = {
    "local": lambda constraint, table: logical_name(table.name),
    "remote": lambda constraint, table: logical_name(
        constraint.elements[0].target_fullname.split(".")[-2]
    ),
    "ix": "ix_%(local)s_%(column_0_name)s",
    "uq": "uq_%(local)s_%(column_0_name)s",
    "ck": "ck_%(local)s_%(constraint_name)s",
    "fk": "fk_%(local)s_%(column_0_name)s_%(remote)s",
    "pk": "pk_%(local)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)
