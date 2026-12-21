"""合并模板菜单升级与企业设备台账，两个分支的数据变更相互独立。"""

revision = "enterprise_merge_01"
down_revision = ("0013_menu_paths", "enterprise_01")


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
