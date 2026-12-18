"""Add dynamic menu metadata for Ant Design Pro static routes.

Revision ID: 0004_admin_menu_dynamic_static
Revises: 0003_remaining_table_comments
"""

from alembic import op
import sqlalchemy as sa


revision = "0004_admin_menu_dynamic_static"
down_revision = "0003_remaining_table_comments"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "admin_menu",
        sa.Column(
            "code",
            sa.String(length=64, collation="ascii_bin"),
            nullable=True,
            comment="菜单编码，用于匹配静态路由和 Casbin 菜单权限",
        ),
    )
    op.add_column(
        "admin_menu",
        sa.Column("icon", sa.String(length=100), nullable=True, comment="Ant Design 图标名称"),
    )
    op.add_column(
        "admin_menu",
        sa.Column(
            "menu_type",
            sa.String(length=16),
            nullable=True,
            comment="菜单类型：catalog 目录，menu 页面菜单，link 外部链接",
        ),
    )
    op.add_column(
        "admin_menu",
        sa.Column(
            "is_visible",
            sa.Boolean(),
            server_default=sa.text("1"),
            nullable=False,
            comment="是否在动态菜单中显示",
        ),
    )
    op.add_column(
        "admin_menu",
        sa.Column("external_url", sa.String(length=512), nullable=True, comment="外部链接地址"),
    )
    op.add_column(
        "admin_menu",
        sa.Column("target", sa.String(length=16), nullable=True, comment="链接打开方式，例如 _blank"),
    )
    op.add_column(
        "admin_menu",
        sa.Column(
            "hide_children_in_menu",
            sa.Boolean(),
            server_default=sa.text("0"),
            nullable=False,
            comment="是否在 ProLayout 菜单中隐藏子菜单",
        ),
    )
    op.add_column(
        "admin_menu",
        sa.Column(
            "flat_menu",
            sa.Boolean(),
            server_default=sa.text("0"),
            nullable=False,
            comment="是否隐藏当前项并将子菜单提升到同级",
        ),
    )
    op.add_column(
        "admin_menu",
        sa.Column(
            "hide_in_breadcrumb",
            sa.Boolean(),
            server_default=sa.text("0"),
            nullable=False,
            comment="是否在面包屑中隐藏",
        ),
    )

    op.execute(
        sa.text(
            "UPDATE admin_menu "
            "SET code = CONCAT('legacy_menu_', id), "
            "menu_type = CASE "
            "WHEN path IS NULL OR TRIM(path) = '' THEN 'catalog' "
            "ELSE 'menu' END "
            "WHERE code IS NULL OR menu_type IS NULL"
        )
    )
    op.alter_column(
        "admin_menu",
        "code",
        existing_type=sa.String(length=64, collation="ascii_bin"),
        existing_nullable=True,
        nullable=False,
        comment="菜单编码，用于匹配静态路由和 Casbin 菜单权限",
    )
    op.alter_column(
        "admin_menu",
        "menu_type",
        existing_type=sa.String(length=16),
        existing_nullable=True,
        nullable=False,
        server_default=sa.text("'menu'"),
        comment="菜单类型：catalog 目录，menu 页面菜单，link 外部链接",
    )
    op.create_unique_constraint("uq_admin_menu_code", "admin_menu", ["code"])

    # Existing installations may already have a super_admin role assignment.
    # Give that built-in role visibility of all dynamically loaded menus.
    op.execute(
        sa.text(
            "INSERT INTO casbin_rule (ptype, v0, v1, v2, v3, v4, v5) "
            "SELECT 'p', 'super_admin', '/__menu__/*', 'MENU', '', '', '' "
            "WHERE EXISTS ("
            "  SELECT 1 FROM casbin_rule WHERE ptype = 'g' AND v1 = 'super_admin'"
            ") AND NOT EXISTS ("
            "  SELECT 1 FROM casbin_rule "
            "  WHERE ptype = 'p' AND v0 = 'super_admin' "
            "    AND v1 = '/__menu__/*' AND v2 = 'MENU'"
            ")"
        )
    )
    op.execute(
        sa.text(
            "UPDATE policy_revision "
            "SET version = version + 1, updated_at = UTC_TIMESTAMP() "
            "WHERE id = 1 AND EXISTS ("
            "  SELECT 1 FROM casbin_rule WHERE ptype = 'g' AND v1 = 'super_admin'"
            ")"
        )
    )


def downgrade() -> None:
    op.execute(
        sa.text(
            "DELETE FROM casbin_rule "
            "WHERE ptype = 'p' AND v0 = 'super_admin' "
            "AND v1 = '/__menu__/*' AND v2 = 'MENU'"
        )
    )
    op.drop_constraint("uq_admin_menu_code", "admin_menu", type_="unique")
    op.drop_column("admin_menu", "hide_in_breadcrumb")
    op.drop_column("admin_menu", "flat_menu")
    op.drop_column("admin_menu", "hide_children_in_menu")
    op.drop_column("admin_menu", "target")
    op.drop_column("admin_menu", "external_url")
    op.drop_column("admin_menu", "is_visible")
    op.drop_column("admin_menu", "menu_type")
    op.drop_column("admin_menu", "icon")
    op.drop_column("admin_menu", "code")
