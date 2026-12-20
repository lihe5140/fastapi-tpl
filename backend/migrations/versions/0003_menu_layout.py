"""Flatten built-in system menus and move diagnostics to developer tools."""

from alembic import op

revision = "0003_menu_layout"
down_revision = "0002_api_resources"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
      UPDATE admin_menu m
      JOIN admin_menu a ON a.code='admin'
      JOIN admin_menu p ON p.code='admin.permissions' AND p.parent_id=a.id
      SET m.parent_id=a.id, m.sort_order=IF(m.code='admin.roles',20,30)
      WHERE m.parent_id=p.id AND m.code IN ('admin.roles','admin.menus')
        AND p.name='权限管理' AND p.path='/admin/permissions'
    """)
    op.execute("""
      UPDATE admin_menu m JOIN admin_menu a ON a.code='admin' AND m.parent_id=a.id
      SET m.name='开发工具',m.parent_id=NULL,m.sort_order=90
      WHERE m.code='admin.permissions' AND m.name='权限管理' AND m.path='/admin/permissions'
    """)
    op.execute("UPDATE admin_menu SET sort_order=40 WHERE code='admin.logs' AND sort_order=30")


def downgrade() -> None:
    op.execute("""
      UPDATE admin_menu m
      JOIN admin_menu a ON a.code='admin' AND m.parent_id=a.id
      JOIN admin_menu p ON p.code='admin.permissions' AND p.name='开发工具'
      SET m.parent_id=p.id, m.sort_order=IF(m.code='admin.roles',10,20)
      WHERE m.code IN ('admin.roles','admin.menus')
    """)
    op.execute("""
      UPDATE admin_menu m JOIN admin_menu a ON a.code='admin'
      SET m.name='权限管理',m.parent_id=a.id,m.sort_order=20
      WHERE m.code='admin.permissions' AND m.name='开发工具' AND m.parent_id IS NULL
    """)
    op.execute("UPDATE admin_menu SET sort_order=30 WHERE code='admin.logs' AND sort_order=40")
