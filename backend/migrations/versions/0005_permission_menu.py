"""Rename the default permission catalog without changing existing grants."""

from alembic import op

revision = "0005_permission_menu"
down_revision = "0004_role_remark"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        UPDATE admin_menu SET name='权限管理'
        WHERE code='admin.permissions' AND name='开发工具'
          AND path='/admin/permissions' AND parent_id IS NULL
    """)


def downgrade() -> None:
    op.execute("""
        UPDATE admin_menu SET name='开发工具'
        WHERE code='admin.permissions' AND name='权限管理'
          AND path='/admin/permissions' AND parent_id IS NULL
    """)
