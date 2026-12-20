"""storage

Revision ID: 0010_files
Revises: 0009_dictionary
Create Date: 2026-12-20 16:02:14.672401+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0010_files"
down_revision: str | None = "0009_dictionary"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "sys_file",
        sa.Column("id", sa.BigInteger(), nullable=False, comment="文件 ID"),
        sa.Column("file_code", sa.String(length=64), nullable=False, comment="对外文件标识"),
        sa.Column("original_name", sa.String(length=255), nullable=False, comment="原始文件名"),
        sa.Column("object_key", sa.String(length=255), nullable=False, comment="存储对象键"),
        sa.Column("storage_type", sa.String(length=32), nullable=False, comment="存储驱动"),
        sa.Column("storage_name", sa.String(length=64), nullable=False, comment="存储实例"),
        sa.Column("extension", sa.String(length=16), nullable=False, comment="扩展名"),
        sa.Column("mime_type", sa.String(length=128), nullable=False, comment="实际内容类型"),
        sa.Column("size", sa.BigInteger(), nullable=False, comment="文件字节数"),
        sa.Column("sha256", sa.String(length=64), nullable=False, comment="文件摘要"),
        sa.Column("category", sa.String(length=32), nullable=False, comment="文件分类"),
        sa.Column("visibility", sa.String(length=16), nullable=False, comment="访问级别"),
        sa.Column("uploader_type", sa.String(length=16), nullable=False, comment="上传人类型"),
        sa.Column("uploader_id", sa.BigInteger(), nullable=True, comment="上传人 ID"),
        sa.Column("status", sa.String(length=24), nullable=False, comment="文件状态"),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="上传时间"),
        sa.Column("updated_at", sa.DateTime(), nullable=False, comment="更新时间"),
        sa.Column("deleted_at", sa.DateTime(), nullable=True, comment="回收时间"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sys_file")),
        sa.UniqueConstraint("file_code", name=op.f("uq_sys_file_file_code")),
        sa.UniqueConstraint("storage_name", "object_key", name=op.f("uq_sys_file_storage_name")),
        comment="私有文件元数据",
    )
    op.create_index("ix_file_cleanup", "sys_file", ["status", "deleted_at"], unique=False)
    op.create_index(
        "ix_file_owner",
        "sys_file",
        ["uploader_type", "uploader_id", "status", "created_at"],
        unique=False,
    )
    op.create_index(op.f("ix_sys_file_category"), "sys_file", ["category"], unique=False)
    op.create_table(
        "sys_file_reference",
        sa.Column("id", sa.BigInteger(), nullable=False, comment="引用 ID"),
        sa.Column("file_id", sa.BigInteger(), nullable=False, comment="文件 ID"),
        sa.Column("business_type", sa.String(length=64), nullable=False, comment="业务类型"),
        sa.Column("business_id", sa.BigInteger(), nullable=False, comment="业务记录 ID"),
        sa.Column("field_name", sa.String(length=64), nullable=False, comment="引用字段"),
        sa.Column("sort_order", sa.Integer(), nullable=False, comment="排序"),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="绑定时间"),
        sa.ForeignKeyConstraint(
            ["file_id"], ["sys_file.id"], name=op.f("fk_sys_file_reference_file_id_sys_file")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sys_file_reference")),
        sa.UniqueConstraint(
            "file_id",
            "business_type",
            "business_id",
            "field_name",
            name=op.f("uq_sys_file_reference_file_id"),
        ),
        comment="文件业务引用",
    )
    op.create_index(
        "ix_file_business",
        "sys_file_reference",
        ["business_type", "business_id", "field_name"],
        unique=False,
    )

    op.execute("""
        INSERT INTO admin_menu
            (code,parent_id,name,path,icon,menu_type,sort_order,status,created_at,updated_at)
        SELECT 'files',NULL,'文件管理','/files','folder',
               'catalog',18,'active',NOW(),NOW()
        FROM admin_menu m WHERE m.code='admin'
        AND NOT EXISTS (SELECT 1 FROM admin_menu
            WHERE code='files' OR path='/files')
    """)
    op.execute("""
        INSERT INTO admin_menu
            (code,parent_id,name,path,icon,menu_type,sort_order,status,created_at,updated_at)
        SELECT 'files.list',m.id,'文件列表','/files/list','file',
               'menu',10,'active',NOW(),NOW()
        FROM admin_menu m WHERE m.code='files'
        AND NOT EXISTS (SELECT 1 FROM admin_menu
            WHERE code='files.list' OR path='/files/list')
    """)
    op.execute("""
        INSERT INTO admin_menu
            (code,parent_id,name,path,icon,menu_type,sort_order,status,created_at,updated_at)
        SELECT 'files.recycle',m.id,'回收站','/files/recycle','delete',
               'menu',20,'active',NOW(),NOW()
        FROM admin_menu m WHERE m.code='files'
        AND NOT EXISTS (SELECT 1 FROM admin_menu
            WHERE code='files.recycle' OR path='/files/recycle')
    """)


def downgrade() -> None:
    op.execute("""
        DELETE m FROM admin_menu m LEFT JOIN admin_menu child ON child.parent_id=m.id
        WHERE m.code='files.recycle' AND m.path='/files/recycle'
        AND m.name='回收站' AND child.id IS NULL
    """)
    op.execute("""
        DELETE m FROM admin_menu m LEFT JOIN admin_menu child ON child.parent_id=m.id
        WHERE m.code='files.list' AND m.path='/files/list'
        AND m.name='文件列表' AND child.id IS NULL
    """)
    op.execute("""
        DELETE m FROM admin_menu m LEFT JOIN admin_menu child ON child.parent_id=m.id
        WHERE m.code='files' AND m.path='/files'
        AND m.name='文件管理' AND child.id IS NULL
    """)
    op.drop_index("ix_file_business", table_name="sys_file_reference")
    op.drop_table("sys_file_reference")
    op.drop_index(op.f("ix_sys_file_category"), table_name="sys_file")
    op.drop_index("ix_file_owner", table_name="sys_file")
    op.drop_index("ix_file_cleanup", table_name="sys_file")
    op.drop_table("sys_file")
