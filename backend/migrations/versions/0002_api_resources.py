"""API resources

Revision ID: 0002_api_resources
Revises: 0001_initial
Create Date: 2026-12-20 07:56:02.054910+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_api_resources"
down_revision: str | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "admin_api_resources",
        sa.Column("id", sa.BigInteger(), nullable=False, comment="资源主键 ID"),
        sa.Column("code", sa.String(length=128), nullable=False, comment="稳定权限编码"),
        sa.Column("module", sa.String(length=64), nullable=False, comment="所属业务模块"),
        sa.Column("group_name", sa.String(length=100), nullable=False, comment="资源分组"),
        sa.Column("name", sa.String(length=128), nullable=False, comment="资源名称"),
        sa.Column("method", sa.String(length=16), nullable=False, comment="请求方法"),
        sa.Column(
            "path",
            sa.String(length=255, collation="ascii_bin"),
            nullable=False,
            comment="接口路径模板",
        ),
        sa.Column("description", sa.String(length=500), nullable=False, comment="资源说明"),
        sa.Column("sort", sa.Integer(), nullable=False, comment="显示顺序"),
        sa.Column(
            "status",
            sa.String(length=16),
            nullable=False,
            comment="资源状态：active 正常，inactive 已失效",
        ),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="创建时间"),
        sa.Column("updated_at", sa.DateTime(), nullable=False, comment="最后更新时间"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_admin_api_resources")),
        sa.UniqueConstraint("code", name="uq_api_resource_code"),
        sa.UniqueConstraint("method", "path", name="uq_api_resource_route"),
        comment="管理端可授权 API 目录",
    )


def downgrade() -> None:
    op.drop_table("admin_api_resources")
