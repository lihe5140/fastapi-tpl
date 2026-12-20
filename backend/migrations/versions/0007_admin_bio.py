"""Add the administrator's optional personal introduction."""

import sqlalchemy as sa
from alembic import op

revision = "0007_admin_bio"
down_revision = "0006_china_time"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "admin_profile", sa.Column("bio", sa.String(500), nullable=True, comment="个人简介")
    )


def downgrade() -> None:
    op.drop_column("admin_profile", "bio")
