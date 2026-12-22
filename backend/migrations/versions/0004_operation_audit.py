"""操作日志的请求追踪、业务标识与脱敏载荷。"""

import sqlalchemy as sa
from alembic import op

from app.database.base import table_name

revision = "0004_operation_audit"
down_revision = "0003_menu_codes"


def upgrade() -> None:
    table = table_name("sys_operation_log")
    for name, kind, comment in (
        ("request_id", sa.String(64), "请求追踪 ID"),
        ("business_id", sa.String(64), "业务对象标识"),
        ("request_body", sa.JSON(), "脱敏请求载荷"),
        ("changes", sa.JSON(), "脱敏字段变更"),
    ):
        op.add_column(table, sa.Column(name, kind, nullable=True, comment=comment))
    op.create_index("ix_operation_request_id", table, ["request_id"])
    op.create_index("ix_operation_module_business", table, ["module", "business_id"])


def downgrade() -> None:
    table = table_name("sys_operation_log")
    op.drop_index("ix_operation_module_business", table_name=table)
    op.drop_index("ix_operation_request_id", table_name=table)
    for name in ("changes", "request_body", "business_id", "request_id"):
        op.drop_column(table, name)
