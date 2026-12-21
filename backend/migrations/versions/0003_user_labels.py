"""统一内置用户菜单名称及旧开发库的管理表注释。"""

from alembic import op

revision = "0003_user_labels"
down_revision = "0002_user_management"


def upgrade() -> None:
    # 新安装由 seed 写入，保留企业改名、改路径和重新分组的菜单。
    op.execute("""
        UPDATE admin_menu AS child JOIN admin_menu AS parent ON parent.id = child.parent_id
        SET child.name = '用户管理'
        WHERE child.code = 'users.accounts' AND child.name = '客户端用户'
          AND child.path = '/users/accounts' AND child.menu_type = 'menu'
          AND parent.code = 'users'
    """)
    op.execute("ALTER TABLE user_management COMMENT = '用户内部管理信息'")
    op.execute("ALTER TABLE user_management MODIFY user_id BIGINT NOT NULL COMMENT '用户 ID'")


def downgrade() -> None:
    # 0002 的合并后定义已使用新注释。无法区分用户自行改名与模板更新，回退保留显示名。
    pass
