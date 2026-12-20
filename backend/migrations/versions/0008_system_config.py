"""Store runtime configuration and add the settings menu on existing installations."""

import sqlalchemy as sa
from alembic import op

revision = "0008_system_config"
down_revision = "0007_admin_bio"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "sys_config",
        sa.Column("config_key", sa.String(length=128), nullable=False, comment="分组.字段"),
        sa.Column("group_code", sa.String(length=48), nullable=False, comment="配置组编码"),
        sa.Column("config_value", sa.JSON(), nullable=False, comment="配置值"),
        sa.Column("updated_by", sa.BigInteger(), nullable=False, comment="最后修改管理员 ID"),
        sa.Column("updated_at", sa.DateTime(), nullable=False, comment="更新时间"),
        sa.PrimaryKeyConstraint("config_key", name=op.f("pk_sys_config")),
        comment="企业运行参数覆盖值",
    )
    op.create_index(op.f("ix_sys_config_group_code"), "sys_config", ["group_code"], unique=False)
    op.create_table(
        "sys_config_history",
        sa.Column("id", sa.BigInteger(), nullable=False, comment="变更记录 ID"),
        sa.Column("group_code", sa.String(length=48), nullable=False, comment="配置组编码"),
        sa.Column("revision", sa.BigInteger(), nullable=False, comment="变更后版本号"),
        sa.Column("operation", sa.String(length=16), nullable=False, comment="保存或恢复默认值"),
        sa.Column("before_value", sa.JSON(), nullable=False, comment="修改前的变更字段"),
        sa.Column("after_value", sa.JSON(), nullable=False, comment="修改后的变更字段"),
        sa.Column("operator_id", sa.BigInteger(), nullable=False, comment="操作管理员 ID"),
        sa.Column("operator_name", sa.String(length=64), nullable=False, comment="操作账号"),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="修改时间"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sys_config_history")),
        sa.UniqueConstraint("group_code", "revision", name="uq_config_group_revision"),
        comment="配置组变更历史",
    )
    op.create_table(
        "sys_config_revision",
        sa.Column("group_code", sa.String(length=48), nullable=False, comment="配置组编码"),
        sa.Column("version", sa.BigInteger(), nullable=False, comment="当前版本号"),
        sa.PrimaryKeyConstraint("group_code", name=op.f("pk_sys_config_revision")),
        comment="配置组并发版本",
    )

    # 新库的菜单由 seed_data 创建，已有实例只补齐未占用的编码与路径。
    op.execute("""
        INSERT INTO admin_menu
            (code,name,path,icon,menu_type,sort_order,status,created_at,updated_at)
        SELECT 'settings','系统配置','/settings','control','catalog',15,'active',NOW(),NOW()
        FROM admin_menu a WHERE a.code='admin'
        AND NOT EXISTS (SELECT 1 FROM admin_menu
            WHERE code='settings' OR path='/settings')
    """)
    op.execute("""
        INSERT INTO admin_menu
            (code,parent_id,name,path,icon,menu_type,sort_order,status,created_at,updated_at)
        SELECT 'settings.parameters',m.id,'参数设置','/settings/parameters','setting',
               'menu',10,'active',NOW(),NOW()
        FROM admin_menu m WHERE m.code='settings' AND m.path='/settings'
        AND m.menu_type='catalog'
        AND NOT EXISTS (SELECT 1 FROM admin_menu
            WHERE code='settings.parameters' OR path='/settings/parameters')
    """)


def downgrade() -> None:
    op.execute("""
        DELETE m FROM admin_menu m JOIN admin_menu p ON p.id=m.parent_id
        LEFT JOIN admin_menu child ON child.parent_id=m.id
        WHERE p.code='settings' AND m.code='settings.parameters'
        AND m.name='参数设置' AND m.path='/settings/parameters' AND child.id IS NULL
    """)
    op.execute("""
        DELETE m FROM admin_menu m LEFT JOIN admin_menu child ON child.parent_id=m.id
        WHERE m.code='settings' AND m.path='/settings' AND m.name='系统配置'
        AND m.parent_id IS NULL AND child.id IS NULL
    """)
    op.drop_table("sys_config_revision")
    op.drop_table("sys_config_history")
    op.drop_index(op.f("ix_sys_config_group_code"), table_name="sys_config")
    op.drop_table("sys_config")
