"""合并企业设备分支和模板操作审计迁移。"""

revision = "enterprise_merge_audit"
down_revision = ("enterprise_merge_menus", "0004_operation_audit")


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
