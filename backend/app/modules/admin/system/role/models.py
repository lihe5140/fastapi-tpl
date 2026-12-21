from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.time import china_now
from app.database.base import Base, table_name


class AdminRole(Base):
    __tablename__ = table_name("admin_role")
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
