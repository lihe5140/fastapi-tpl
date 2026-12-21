"""organization

Revision ID: 0011_department
Revises: 0010_files
Create Date: 2026-12-21 00:04:44.124537+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

revision: str = "0011_department"
down_revision: str | None = "0010_files"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # MySQL DDL 会隐式提交，必须在首次建表前检查预留字段。
    if not op.get_context().as_sql:
        conflicts = (
            op.get_bind()
            .execute(
                sa.text(
                    "SELECT admin_id,department_id FROM admin_profile "
                    "WHERE department_id IS NOT NULL"
                )
            )
            .all()
        )
        if conflicts:
            raise RuntimeError(f"请先备份并映射已有部门归属 (admin_id, department_id): {conflicts}")

    op.create_table(
        "admin_department",
        sa.Column("id", sa.BigInteger(), nullable=False, comment="部门 ID"),
        sa.Column("parent_id", sa.BigInteger(), nullable=True, comment="上级部门 ID"),
        sa.Column(
            "parent_key",
            sa.BigInteger(),
            sa.Computed("IFNULL(parent_id, 0)", persisted=True),
            nullable=False,
            comment="同级唯一约束用父级键，顶级为零",
        ),
        sa.Column("name", sa.String(length=64), nullable=False, comment="部门名称"),
        sa.Column("code", sa.String(length=64), nullable=False, comment="全局唯一部门编码"),
        sa.Column("leader_id", sa.BigInteger(), nullable=True, comment="负责人账号 ID"),
        sa.Column("phone", sa.String(length=32), nullable=True, comment="联系电话"),
        sa.Column("email", sa.String(length=128), nullable=True, comment="联系邮箱"),
        sa.Column("sort_order", sa.Integer(), nullable=False, comment="同级排序"),
        sa.Column("status", sa.String(length=16), nullable=False, comment="部门状态"),
        sa.Column("remark", sa.String(length=500), nullable=True, comment="备注"),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="创建时间"),
        sa.Column("updated_at", sa.DateTime(), nullable=False, comment="更新时间"),
        sa.ForeignKeyConstraint(
            ["leader_id"],
            ["admin_account.id"],
            name=op.f("fk_admin_department_leader_id_admin_account"),
        ),
        sa.ForeignKeyConstraint(
            ["parent_id"],
            ["admin_department.id"],
            name=op.f("fk_admin_department_parent_id_admin_department"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_admin_department")),
        sa.UniqueConstraint("code", name=op.f("uq_admin_department_code")),
        sa.UniqueConstraint("parent_key", "name", name="uq_department_sibling_name"),
        comment="管理员部门",
    )
    op.create_index(
        op.f("ix_admin_department_leader_id"), "admin_department", ["leader_id"], unique=False
    )
    op.create_index(
        op.f("ix_admin_department_parent_id"), "admin_department", ["parent_id"], unique=False
    )
    op.alter_column(
        "admin_profile",
        "department_id",
        existing_type=mysql.BIGINT(),
        comment="所属部门 ID",
        existing_comment="部门 ID，预留字段",
        existing_nullable=True,
    )
    op.create_index(
        op.f("ix_admin_profile_department_id"), "admin_profile", ["department_id"], unique=False
    )
    op.create_foreign_key(
        op.f("fk_admin_profile_department_id_admin_department"),
        "admin_profile",
        "admin_department",
        ["department_id"],
        ["id"],
    )

    op.execute("""
        INSERT INTO admin_menu
            (code,parent_id,name,path,icon,menu_type,sort_order,status,created_at,updated_at)
        SELECT 'admin.departments',m.id,'部门管理','/admin/departments','apartment',
               'menu',15,'active',NOW(),NOW()
        FROM admin_menu m WHERE m.code='admin' AND m.menu_type='catalog'
        AND NOT EXISTS (SELECT 1 FROM admin_menu
            WHERE code='admin.departments' OR path='/admin/departments')
    """)


def downgrade() -> None:
    op.execute("""
        DELETE m FROM admin_menu m JOIN admin_menu parent ON m.parent_id=parent.id
        LEFT JOIN admin_menu child ON child.parent_id=m.id
        WHERE m.code='admin.departments' AND m.path='/admin/departments'
        AND m.name='部门管理' AND parent.code='admin' AND child.id IS NULL
    """)
    op.drop_constraint(
        op.f("fk_admin_profile_department_id_admin_department"), "admin_profile", type_="foreignkey"
    )
    op.drop_index(op.f("ix_admin_profile_department_id"), table_name="admin_profile")
    op.alter_column(
        "admin_profile",
        "department_id",
        existing_type=mysql.BIGINT(),
        comment="部门 ID，预留字段",
        existing_comment="所属部门 ID",
        existing_nullable=True,
    )
    op.drop_table("admin_department")
