"""dictionary

Revision ID: 0009_dictionary
Revises: 0008_system_config
Create Date: 2026-12-20 15:53:26.899216+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009_dictionary"
down_revision: str | None = "0008_system_config"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "sys_dict_type",
        sa.Column("name", sa.String(length=64), nullable=False, comment="字典名称"),
        sa.Column("code", sa.String(length=64), nullable=False, comment="字典编码"),
        sa.Column("value_type", sa.String(length=16), nullable=False, comment="值类型"),
        sa.Column("id", sa.BigInteger(), nullable=False, comment="主键"),
        sa.Column("is_builtin", sa.Boolean(), nullable=False, comment="是否内置"),
        sa.Column("status", sa.String(length=16), nullable=False, comment="启用状态"),
        sa.Column("sort_order", sa.Integer(), nullable=False, comment="排序值"),
        sa.Column("remark", sa.String(length=255), nullable=False, comment="备注"),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="创建时间"),
        sa.Column("updated_at", sa.DateTime(), nullable=False, comment="更新时间"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sys_dict_type")),
        sa.UniqueConstraint("code", name=op.f("uq_sys_dict_type_code")),
        comment="字典类型",
    )
    op.create_table(
        "sys_dict_item",
        sa.Column("dict_type_id", sa.BigInteger(), nullable=False, comment="字典类型 ID"),
        sa.Column("label", sa.String(length=64), nullable=False, comment="显示名称"),
        sa.Column("value", sa.String(length=128), nullable=False, comment="实际值"),
        sa.Column("color", sa.String(length=16), nullable=False, comment="标签颜色"),
        sa.Column("icon", sa.String(length=64), nullable=False, comment="图标"),
        sa.Column("is_default", sa.Boolean(), nullable=False, comment="是否默认"),
        sa.Column("id", sa.BigInteger(), nullable=False, comment="主键"),
        sa.Column("is_builtin", sa.Boolean(), nullable=False, comment="是否内置"),
        sa.Column("status", sa.String(length=16), nullable=False, comment="启用状态"),
        sa.Column("sort_order", sa.Integer(), nullable=False, comment="排序值"),
        sa.Column("remark", sa.String(length=255), nullable=False, comment="备注"),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="创建时间"),
        sa.Column("updated_at", sa.DateTime(), nullable=False, comment="更新时间"),
        sa.ForeignKeyConstraint(
            ["dict_type_id"],
            ["sys_dict_type.id"],
            name=op.f("fk_sys_dict_item_dict_type_id_sys_dict_type"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sys_dict_item")),
        sa.UniqueConstraint("dict_type_id", "value", name=op.f("uq_sys_dict_item_dict_type_id")),
        comment="字典项",
    )

    op.execute("""
        INSERT INTO admin_menu
            (code,parent_id,name,path,icon,menu_type,sort_order,status,created_at,updated_at)
        SELECT 'settings.dictionaries',m.id,'数据字典','/settings/dictionaries','book',
               'menu',20,'active',NOW(),NOW()
        FROM admin_menu m WHERE m.code='settings' AND m.path='/settings'
        AND m.menu_type='catalog'
        AND NOT EXISTS (SELECT 1 FROM admin_menu
            WHERE code='settings.dictionaries' OR path='/settings/dictionaries')
    """)


def downgrade() -> None:
    op.execute("""
        DELETE m FROM admin_menu m JOIN admin_menu p ON p.id=m.parent_id
        LEFT JOIN admin_menu child ON child.parent_id=m.id
        WHERE p.code='settings' AND m.code='settings.dictionaries'
        AND m.name='数据字典' AND m.path='/settings/dictionaries' AND child.id IS NULL
    """)
    op.drop_table("sys_dict_item")
    op.drop_table("sys_dict_type")
