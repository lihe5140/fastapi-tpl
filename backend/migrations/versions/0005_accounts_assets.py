"""Account session revocation and asset register."""

import sqlalchemy as sa
from alembic import op

revision = "0005_accounts_assets"
down_revision = "0004_admin_menu_dynamic_static"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "admin_account",
        sa.Column(
            "session_version",
            sa.Integer(),
            nullable=False,
            server_default="0",
            comment="管理员会话版本",
        ),
    )
    op.add_column(
        "admin_account",
        sa.Column(
            "must_change_password",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
            comment="下次登录必须更改密码",
        ),
    )
    op.create_table(
        "asset",
        sa.Column("id", sa.BigInteger(), primary_key=True, comment="资产 ID"),
        sa.Column("name", sa.String(100), nullable=False, comment="资产名称"),
        comment="企业资产登记",
    )
    # Empty installations receive their complete menu from the initial seed.
    op.execute("""
        INSERT INTO admin_menu (code, name, path, sort_order, status, created_at, updated_at)
        SELECT 'assets', '资产登记', '/assets', 20, 'active', UTC_TIMESTAMP(), UTC_TIMESTAMP()
        WHERE EXISTS (SELECT 1 FROM admin_menu)
          AND NOT EXISTS (SELECT 1 FROM admin_menu WHERE code = 'assets' OR path = '/assets')
    """)


def downgrade() -> None:
    # Menu records are customer editable. See the rollback guide.
    op.drop_table("asset")
    op.drop_column("admin_account", "must_change_password")
    op.drop_column("admin_account", "session_version")
