"""Add Chinese descriptions to admin menu table and columns.

Revision ID: 0002_admin_menu_comments
Revises: 0001_initial
"""

from alembic import op
import sqlalchemy as sa


revision = "0002_admin_menu_comments"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


COLUMNS = (
    ("id", sa.BigInteger(), False, "菜单主键 ID", True),
    ("parent_id", sa.BigInteger(), True, "父级菜单 ID；为空表示顶级菜单", False),
    ("name", sa.String(length=64), False, "菜单名称", False),
    ("path", sa.String(length=255), True, "前端路由路径", False),
    ("component", sa.String(length=255), True, "前端页面组件路径", False),
    ("permission_path", sa.String(length=255), True, "关联的 API 权限路径", False),
    ("permission_method", sa.String(length=16), True, "关联的 API HTTP 方法", False),
    ("sort_order", sa.Integer(), False, "同级菜单排序值，值越小越靠前", False),
    (
        "status",
        sa.String(length=16),
        False,
        "菜单状态：active 启用，disabled 禁用",
        False,
    ),
    ("created_at", sa.DateTime(), False, "创建时间", False),
    ("updated_at", sa.DateTime(), False, "最后更新时间", False),
)


def upgrade() -> None:
    op.execute("ALTER TABLE admin_menu COMMENT = '后台菜单'")
    for name, column_type, nullable, comment, autoincrement in COLUMNS:
        op.alter_column(
            "admin_menu",
            name,
            existing_type=column_type,
            existing_nullable=nullable,
            existing_server_default=None,
            existing_autoincrement=autoincrement,
            comment=comment,
        )


def downgrade() -> None:
    for name, column_type, nullable, _comment, autoincrement in COLUMNS:
        op.alter_column(
            "admin_menu",
            name,
            existing_type=column_type,
            existing_nullable=nullable,
            existing_server_default=None,
            existing_autoincrement=autoincrement,
            existing_comment=_comment,
            comment=None,
        )
    op.execute("ALTER TABLE admin_menu COMMENT = ''")
