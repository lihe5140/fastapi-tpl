"""客户端用户管理和会话版本。"""

import sqlalchemy as sa
from alembic import op

revision = "0012_users"
down_revision = "0011_department"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "user_account",
        sa.Column(
            "session_version",
            sa.Integer(),
            server_default="0",
            nullable=False,
            comment="客户端会话版本",
        ),
    )
    op.add_column(
        "user_account",
        sa.Column(
            "must_change_password",
            sa.Boolean(),
            server_default="0",
            nullable=False,
            comment="是否必须修改密码",
        ),
    )
    op.add_column(
        "user_account",
        sa.Column("password_changed_at", sa.DateTime(), nullable=True, comment="最近设置密码时间"),
    )
    op.execute("UPDATE user_refresh_token SET revoked_at=NOW() WHERE revoked_at IS NULL")
    op.execute("""
        INSERT INTO admin_menu
            (code,parent_id,name,path,icon,menu_type,sort_order,status,created_at,updated_at)
        SELECT 'users',NULL,'用户管理','/users','team',
               'catalog',12,'active',NOW(),NOW()
        FROM admin_menu m WHERE m.code='admin'
        AND NOT EXISTS (SELECT 1 FROM admin_menu
            WHERE code='users' OR path='/users')
    """)
    op.execute("""
        INSERT INTO admin_menu
            (code,parent_id,name,path,icon,menu_type,sort_order,status,created_at,updated_at)
        SELECT 'users.accounts',m.id,'客户端用户','/users/accounts','user',
               'menu',10,'active',NOW(),NOW()
        FROM admin_menu m WHERE m.code='users'
        AND NOT EXISTS (SELECT 1 FROM admin_menu
            WHERE code='users.accounts' OR path='/users/accounts')
    """)


def downgrade() -> None:
    op.execute("""
        DELETE m FROM admin_menu m LEFT JOIN admin_menu child ON child.parent_id=m.id
        WHERE m.code='users.accounts' AND m.path='/users/accounts'
        AND m.name='客户端用户' AND child.id IS NULL
    """)
    op.execute("""
        DELETE m FROM admin_menu m LEFT JOIN admin_menu child ON child.parent_id=m.id
        WHERE m.code='users' AND m.path='/users'
        AND m.name='用户管理' AND child.id IS NULL
    """)
    op.drop_column("user_account", "password_changed_at")
    op.drop_column("user_account", "must_change_password")
    op.drop_column("user_account", "session_version")
