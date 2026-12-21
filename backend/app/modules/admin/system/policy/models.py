from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.time import china_now
from app.database.base import Base, table_name


class CasbinRule(Base):
    __tablename__ = table_name("casbin_rule")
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
    __tablename__ = table_name("policy_revision")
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
    __tablename__ = table_name("admin_api_resources")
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
