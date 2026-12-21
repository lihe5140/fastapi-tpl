from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.time import china_now
from app.database.base import Base, table_name


class AdminMenu(Base):
    __tablename__ = table_name("admin_menu")
    __table_args__ = (
        UniqueConstraint("code", name="uq_admin_menu_code"),
        Index("ix_admin_menu_parent_sort", "parent_id", "sort_order"),
        {"comment": "后台菜单"},
    )

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True, comment="菜单主键 ID"
    )
    parent_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey(table_name("admin_menu") + ".id", ondelete="SET NULL"),
        comment="父级菜单 ID；为空表示顶级菜单",
    )
    code: Mapped[str] = mapped_column(
        String(64, collation="ascii_bin"),
        nullable=False,
        comment="菜单编码，用于匹配静态路由和 Casbin 菜单权限",
    )
    name: Mapped[str] = mapped_column(String(64), nullable=False, comment="菜单名称")
    path: Mapped[str | None] = mapped_column(String(255), comment="前端路由路径")
    icon: Mapped[str | None] = mapped_column(String(100), comment="Ant Design 图标名称")
    menu_type: Mapped[str] = mapped_column(
        String(16),
        default="menu",
        server_default=text("'menu'"),
        nullable=False,
        comment="菜单类型：catalog 目录，menu 页面菜单，link 外部链接",
    )
    is_visible: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=text("1"),
        nullable=False,
        comment="是否在动态菜单中显示",
    )
    external_url: Mapped[str | None] = mapped_column(String(512), comment="外部链接地址")
    target: Mapped[str | None] = mapped_column(String(16), comment="链接打开方式，例如 _blank")
    hide_children_in_menu: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=text("0"),
        nullable=False,
        comment="是否在 ProLayout 菜单中隐藏子菜单",
    )
    flat_menu: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=text("0"),
        nullable=False,
        comment="是否隐藏当前项并将子菜单提升到同级",
    )
    hide_in_breadcrumb: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=text("0"),
        nullable=False,
        comment="是否在面包屑中隐藏",
    )
    component: Mapped[str | None] = mapped_column(String(255), comment="前端页面组件路径")
    permission_path: Mapped[str | None] = mapped_column(String(255), comment="关联的 API 权限路径")
    permission_method: Mapped[str | None] = mapped_column(
        String(16), comment="关联的 API HTTP 方法"
    )
    sort_order: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="同级菜单排序值，值越小越靠前"
    )
    status: Mapped[str] = mapped_column(
        String(16),
        default="active",
        nullable=False,
        comment="菜单状态：active 启用，disabled 禁用",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=china_now, nullable=False, comment="创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=china_now, onupdate=china_now, nullable=False, comment="最后更新时间"
    )
