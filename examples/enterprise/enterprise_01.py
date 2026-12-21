"""Company extension. Apply after the template schema."""

import sqlalchemy as sa
from alembic import op

from app.database.base import table_name

revision = "enterprise_01"
down_revision = "0001_initial"


def upgrade() -> None:
    op.create_table(
        table_name("equipment"),
        sa.Column("id", sa.BigInteger(), primary_key=True, comment="设备 ID"),
        sa.Column("name", sa.String(100), nullable=False, comment="设备名称"),
        sa.Column("serial", sa.String(64), nullable=False, unique=True, comment="设备编号"),
        comment="企业设备台账",
    )
    menu = table_name("admin_menu")
    op.execute(f"""
        INSERT INTO `{menu}`
            (code,name,path,icon,menu_type,sort_order,status,created_at,updated_at)
        SELECT 'equipment','设备台账','/equipment','inbox','menu',30,'active',NOW(),NOW()
        WHERE EXISTS (SELECT 1 FROM `{menu}`
                      WHERE code IN ('admin','system') AND menu_type='catalog')
    """)


def downgrade() -> None:
    raise RuntimeError("保留设备数据，停写后从备份恢复")
