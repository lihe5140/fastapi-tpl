"""Join the enterprise equipment branch and client management migration."""

revision = "enterprise_merge_03"
down_revision = ("enterprise_01", "0002_user_management")


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
