"""Store optional role remarks."""

import sqlalchemy as sa
from alembic import op

revision = "0004_role_remark"
down_revision = "0003_menu_layout"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "admin_role", sa.Column("remark", sa.String(500), nullable=True, comment="角色备注")
    )


def downgrade() -> None:
    op.drop_column("admin_role", "remark")
