"""客户端用户内部管理信息，首次管理操作时写入。"""

import sqlalchemy as sa
from alembic import op

revision = "0002_user_management"
down_revision = "0001_initial"


def upgrade() -> None:
    op.create_table(
        "user_management",
        sa.Column(
            "user_id",
            sa.BigInteger(),
            sa.ForeignKey("user_account.id", ondelete="CASCADE"),
            primary_key=True,
            autoincrement=False,
            comment="客户端用户 ID",
        ),
        sa.Column("remark", sa.String(500), comment="内部管理备注"),
        sa.Column("disabled_reason", sa.String(255), comment="当前停用原因"),
        sa.Column("disabled_at", sa.DateTime(), comment="当前停用时间"),
        sa.Column("disabled_by", sa.BigInteger(), comment="停用管理员 ID"),
        sa.Column("updated_by", sa.BigInteger(), nullable=False, comment="最后操作管理员 ID"),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="创建时间"),
        sa.Column("updated_at", sa.DateTime(), nullable=False, comment="更新时间"),
        comment="客户端用户内部管理信息",
    )


def downgrade() -> None:
    op.drop_table("user_management")
