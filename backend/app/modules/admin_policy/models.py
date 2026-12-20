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
from app.database.base import Base


class AdminRole(Base):
    __tablename__ = "admin_role"
    __table_args__ = (
        UniqueConstraint("code", name="uq_admin_role_code"),
        {"comment": "后台管理员角色"},
    )

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True, comment="角色主键 ID"
    )
    remark: Mapped[str | None] = mapped_column(String(500), comment="角色备注")
    name: Mapped[str] = mapped_column(String(64), nullable=False, comment="角色显示名称")
    code: Mapped[str] = mapped_column(String(64), nullable=False, comment="角色唯一编码")
    status: Mapped[str] = mapped_column(
        String(16),
        default="active",
        nullable=False,
        comment="角色状态：active 启用，disabled 禁用",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=china_now, nullable=False, comment="角色创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=china_now,
        onupdate=china_now,
        nullable=False,
        comment="角色最后更新时间",
    )


class AdminMenu(Base):
    __tablename__ = "admin_menu"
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
        ForeignKey("admin_menu.id", ondelete="SET NULL"),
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


class CasbinRule(Base):
    __tablename__ = "casbin_rule"
    __table_args__ = (
        UniqueConstraint("ptype", "v0", "v1", "v2", "v3", "v4", "v5", name="uq_casbin_rule"),
        Index("ix_casbin_rule_ptype_v0", "ptype", "v0"),
        {"comment": "Casbin 权限策略规则"},
    )

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True, comment="策略规则主键 ID"
    )
    ptype: Mapped[str] = mapped_column(
        String(16, collation="ascii_bin"),
        nullable=False,
        comment="Casbin 规则类型：p 表示权限策略，g 表示角色关系",
    )
    v0: Mapped[str] = mapped_column(
        String(255, collation="ascii_bin"),
        default="",
        nullable=False,
        comment="规则字段 v0：策略主体或角色成员",
    )
    v1: Mapped[str] = mapped_column(
        String(255, collation="ascii_bin"),
        default="",
        nullable=False,
        comment="规则字段 v1：策略资源或目标角色",
    )
    v2: Mapped[str] = mapped_column(
        String(255, collation="ascii_bin"),
        default="",
        nullable=False,
        comment="规则字段 v2：策略操作",
    )
    v3: Mapped[str] = mapped_column(
        String(255, collation="ascii_bin"),
        default="",
        nullable=False,
        comment="规则扩展字段 v3",
    )
    v4: Mapped[str] = mapped_column(
        String(255, collation="ascii_bin"),
        default="",
        nullable=False,
        comment="规则扩展字段 v4",
    )
    v5: Mapped[str] = mapped_column(
        String(255, collation="ascii_bin"),
        default="",
        nullable=False,
        comment="规则扩展字段 v5",
    )


class PolicyRevision(Base):
    __tablename__ = "policy_revision"
    __table_args__ = {"comment": "Casbin 权限策略版本"}

    id: Mapped[int] = mapped_column(Integer, primary_key=True, comment="版本记录主键 ID")
    version: Mapped[int] = mapped_column(
        BigInteger, default=0, nullable=False, comment="当前策略版本号"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=china_now,
        onupdate=china_now,
        nullable=False,
        comment="策略版本最后更新时间",
    )


class AdminApiResource(Base):
    __tablename__ = "admin_api_resources"
    __table_args__ = (
        UniqueConstraint("code", name="uq_api_resource_code"),
        UniqueConstraint("method", "path", name="uq_api_resource_route"),
        {"comment": "管理端可授权 API 目录"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, comment="资源主键 ID")
    code: Mapped[str] = mapped_column(String(128), comment="稳定权限编码")
    module: Mapped[str] = mapped_column(String(64), comment="所属业务模块")
    group_name: Mapped[str] = mapped_column(String(100), comment="资源分组")
    name: Mapped[str] = mapped_column(String(128), comment="资源名称")
    method: Mapped[str] = mapped_column(String(16), comment="请求方法")
    path: Mapped[str] = mapped_column(String(255, collation="ascii_bin"), comment="接口路径模板")
    description: Mapped[str] = mapped_column(String(500), comment="资源说明")
    sort: Mapped[int] = mapped_column(Integer, default=0, comment="显示顺序")
    status: Mapped[str] = mapped_column(
        String(16), comment="资源状态：active 正常，inactive 已失效"
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=china_now, comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=china_now, onupdate=china_now, comment="最后更新时间"
    )
