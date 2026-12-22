"""合并企业设备分支与模板客户端用户名迁移。"""

revision = "enterprise_merge_username"
down_revision = ("enterprise_01", "0002_user_username")


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
