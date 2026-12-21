"""Join the existing equipment extension and the user label migration."""

revision = "enterprise_merge_04"
down_revision = ("enterprise_merge_03", "0003_user_labels")


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
