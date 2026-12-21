"""补充资产示例字段，保留原记录及其主键。"""

import sqlalchemy as sa
from alembic import context, op

from app.database.base import table_name

revision = "0002_asset_example"
down_revision = "0001_initial"


def upgrade() -> None:
    name = table_name("asset")
    for column in (
        sa.Column("category", sa.String(128), comment="资产分类字典值"),
        sa.Column(
            "status", sa.String(16), server_default="active", nullable=False, comment="资产状态"
        ),
        sa.Column("department_id", sa.BigInteger(), comment="归属部门 ID"),
        sa.Column("created_at", sa.DateTime(), comment="创建时间"),
        sa.Column("updated_at", sa.DateTime(), comment="更新时间"),
        sa.Column("created_by", sa.BigInteger(), comment="创建管理员 ID"),
        sa.Column("updated_by", sa.BigInteger(), comment="更新管理员 ID"),
        sa.Column("deleted_at", sa.DateTime(), comment="删除时间"),
    ):
        op.add_column(name, column)
    op.create_index("ix_asset_live", name, ["deleted_at", "id"])
    op.create_index("ix_asset_department", name, ["department_id"])
    op.create_index("ix_asset_owner", name, ["created_by", "deleted_at"])
    op.create_foreign_key(
        "fk_asset_department_id_admin_department",
        name,
        table_name("admin_department"),
        ["department_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    name = table_name("asset")
    # 旧版无法识别软删除和附件，不得静默恢复已删记录或留下孤立引用。
    if not context.is_offline_mode():
        db = op.get_bind()
        if db.scalar(
            sa.text(f"SELECT 1 FROM `{name}` WHERE deleted_at IS NOT NULL LIMIT 1")
        ) or db.scalar(
            sa.text(
                f"SELECT 1 FROM `{table_name('sys_file_reference')}` "
                "WHERE business_type='asset' AND field_name='attachment' LIMIT 1"
            )
        ):
            raise RuntimeError("检测到已删除资产或附件引用，请先备份并处理，拒绝直接降级。")
    op.drop_constraint("fk_asset_department_id_admin_department", name, type_="foreignkey")
    for index in ("ix_asset_owner", "ix_asset_department", "ix_asset_live"):
        op.drop_index(index, table_name=name)
    for column in (
        "deleted_at",
        "updated_by",
        "created_by",
        "updated_at",
        "created_at",
        "department_id",
        "status",
        "category",
    ):
        op.drop_column(name, column)
