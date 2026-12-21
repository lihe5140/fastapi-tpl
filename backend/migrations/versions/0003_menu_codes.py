"""按内置路由统一菜单编码，保留菜单主键、企业自定义路径及角色授权。"""

import sqlalchemy as sa
from alembic import context, op

from app.database.base import table_name

revision = "0003_menu_codes"
down_revision = "0002_asset_example"

# 冻结旧编码、新编码和类型。后续路由调整不改变本次映射。
RENAMES = (
    ("admin", "system", "catalog"),
    ("admin.accounts", "system.accounts", "menu"),
    ("admin.departments", "system.departments", "menu"),
    ("admin.permissions", "developer", "catalog"),
    ("admin.roles", "system.roles", "menu"),
    ("admin.menus", "system.menus", "menu"),
    ("admin.api_resources", "developer.resources", "menu"),
    ("admin.policies", "developer.policies", "menu"),
    ("admin.logs", "logs", "catalog"),
    ("admin.logs.login", "logs.login", "menu"),
    ("admin.logs.operation", "logs.operation", "menu"),
)


def migrate(*, reverse: bool) -> None:
    if context.is_offline_mode():
        raise RuntimeError("菜单编码迁移需要在线核对菜单及授权冲突")
    db = op.get_bind()
    menu = table_name("admin_menu")
    policy = table_name("casbin_rule")
    revision_table = table_name("policy_revision")
    menus = dict(
        db.execute(sa.text(f"SELECT code, menu_type FROM `{menu}` FOR UPDATE")).tuples().all()
    )
    grants = set(
        db.scalars(
            sa.text(f"SELECT v1 FROM `{policy}` WHERE ptype='p' AND v2 IN ('MENU','*') FOR UPDATE")
        )
    )
    changes = []
    for old, new, kind in RENAMES:
        source, target = (new, old) if reverse else (old, new)
        # 企业可能用旧编码创建过外链等其他类型的菜单。
        if menus.get(source) != kind:
            continue
        if target in menus or f"/__menu__/{target}" in grants:
            raise RuntimeError(f"目标菜单编码或授权已存在：{target}")
        changes.append({"src": source, "dst": target})
    if not changes:
        return
    db.execute(sa.text(f"UPDATE `{menu}` SET code=:dst WHERE code=:src"), changes)
    db.execute(
        sa.text(
            f"UPDATE `{policy}` SET v1=:dst WHERE ptype='p' AND v2 IN ('MENU','*') AND v1=:src"
        ),
        [{k: f"/__menu__/{v}" for k, v in pair.items()} for pair in changes],
    )
    db.execute(
        sa.text(
            f"INSERT INTO `{revision_table}` (id, version, updated_at) VALUES (1, 1, NOW()) "
            "ON DUPLICATE KEY UPDATE version=version+1, updated_at=NOW()"
        )
    )


def upgrade() -> None:
    migrate(reverse=False)


def downgrade() -> None:
    migrate(reverse=True)
