"""开发工具使用独立顶级路径，保留菜单编码和授权。"""

from alembic import op

revision = "0014_developer"
down_revision = "0013_menu_paths"

PAGES = (
    ("admin.permissions", "catalog", ""),
    ("admin.api_resources", "menu", "/resources"),
    ("admin.policies", "menu", "/policies"),
)


def _move(source: str, target: str) -> None:
    for code, kind, suffix in PAGES:
        op.execute(f"""
            UPDATE admin_menu AS m
            LEFT JOIN admin_menu AS occupied ON occupied.path = '{target}{suffix}'
            SET m.path = '{target}{suffix}'
            WHERE m.code = '{code}' AND m.menu_type = '{kind}'
              AND CAST(m.path AS BINARY) = '{source}{suffix}' AND occupied.id IS NULL
        """)


def upgrade() -> None:
    _move("/system/developer", "/developer")


def downgrade() -> None:
    _move("/developer", "/system/developer")
