"""生成唯一的客户端用户名，记录用户首次改名时间。"""

import sqlalchemy as sa
from alembic import op

from app.database.base import table_name

revision = "0002_user_username"
down_revision = "0001_initial"


def upgrade() -> None:
    account = table_name("user_account")
    op.add_column(
        account, sa.Column("username", sa.String(64), nullable=True, comment="客户端用户名")
    )
    op.create_unique_constraint("uq_user_account_username", account, ["username"])
    op.add_column(
        account,
        sa.Column(
            "username_changed_at", sa.DateTime(), nullable=True, comment="用户名自主修改时间"
        ),
    )
    # 历史数据按主键生成，保证唯一，保留每个用户的首次修改机会。
    op.execute(f"UPDATE `{account}` SET username=CONCAT('user_', id) WHERE username IS NULL")
    op.alter_column(
        account,
        "username",
        existing_type=sa.String(64),
        nullable=False,
        existing_comment="客户端用户名",
    )


def downgrade() -> None:
    account = table_name("user_account")
    op.drop_column(account, "username_changed_at")
    op.drop_constraint("uq_user_account_username", account, type_="unique")
    op.drop_column(account, "username")
