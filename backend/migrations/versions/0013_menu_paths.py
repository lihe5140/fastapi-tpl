"""对齐内置菜单与前端页面目录，保留自定义路径及授权。"""

from alembic import op

revision = "0013_menu_paths"
down_revision = "0012_users"
branch_labels = None
depends_on = None

# 独立保存历史映射，未来修改初始菜单不影响本次迁移。
PATHS = (
    ("admin", "catalog", "/admin", "/system"),
    ("admin.accounts", "menu", "/admin/accounts", "/system/accounts"),
    ("admin.departments", "menu", "/admin/departments", "/system/departments"),
    ("admin.roles", "menu", "/admin/roles", "/system/roles"),
    ("admin.menus", "menu", "/admin/menus", "/system/menus"),
    ("admin.permissions", "catalog", "/admin/permissions", "/system/developer"),
    ("admin.api_resources", "menu", "/admin/policy-resources", "/system/developer/resources"),
    ("admin.policies", "menu", "/admin/policies", "/system/developer/policies"),
    ("admin.logs", "catalog", "/admin/logs", "/logs"),
    ("admin.logs.login", "menu", "/admin/logs/login", "/logs/login"),
    ("admin.logs.operation", "menu", "/admin/logs/operation", "/logs/operation"),
)


def _move(*, reverse: bool) -> None:
    for code, kind, old, new in PATHS:
        source, target = (new, old) if reverse else (old, new)
        op.execute(f"""
            UPDATE admin_menu AS m
            LEFT JOIN admin_menu AS occupied ON occupied.path = '{target}'
            SET m.path = '{target}'
            WHERE m.code = '{code}' AND m.menu_type = '{kind}'
              AND CAST(m.path AS BINARY) = '{source}' AND occupied.id IS NULL
        """)


def upgrade() -> None:
    _move(reverse=False)


def downgrade() -> None:
    _move(reverse=True)
