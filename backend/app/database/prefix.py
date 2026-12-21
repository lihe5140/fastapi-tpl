"""单库表前缀切换。仅在停写迁移和管理脚本中使用。"""

from collections.abc import Iterable

from pydantic import TypeAdapter
from sqlalchemy import Connection, inspect

from app.core.config import TablePrefix


def rename_sql(
    names: Iterable[str], source: str, target: str, connection: Connection | None
) -> str:
    """一次 MySQL RENAME TABLE 完成全部改名，不复制业务数据。"""
    validator = TypeAdapter(TablePrefix)
    validator.validate_python(source)
    validator.validate_python(target)
    pairs = [(source + name, target + name) for name in sorted(names)]
    for old, new in pairs:
        if not old.isidentifier() or not new.isidentifier() or max(len(old), len(new)) > 64:
            raise ValueError(f"表名不合法或超过 MySQL 长度限制：{old} → {new}")
    if connection is not None:
        inspector = inspect(connection)
        existing = set(inspector.get_table_names())
        missing = {old for old, _ in pairs} - existing
        if missing:
            raise RuntimeError(f"缺少源表，请核对 DATABASE_TABLE_PREFIX：{sorted(missing)}")
        if source != target:
            occupied = existing | set(inspector.get_view_names())
            conflicts = {new for _, new in pairs} & occupied
            if conflicts:
                raise RuntimeError(f"目标已存在，拒绝覆盖：{sorted(conflicts)}")
    if source == target:
        return ""
    return "RENAME TABLE " + ", ".join(f"`{old}` TO `{new}`" for old, new in pairs)
