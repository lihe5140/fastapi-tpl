from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.time import utcnow
from app.database.base import Base


class AdminRole(Base):
    __tablename__ = "admin_role"
    __table_args__ = (UniqueConstraint("code", name="uq_admin_role_code"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow, nullable=False
    )


class AdminMenu(Base):
    __tablename__ = "admin_menu"
    __table_args__ = (Index("ix_admin_menu_parent_sort", "parent_id", "sort_order"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    parent_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("admin_menu.id", ondelete="SET NULL"),
    )
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    path: Mapped[str | None] = mapped_column(String(255))
    component: Mapped[str | None] = mapped_column(String(255))
    permission_path: Mapped[str | None] = mapped_column(String(255))
    permission_method: Mapped[str | None] = mapped_column(String(16))
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow, nullable=False
    )


class CasbinRule(Base):
    __tablename__ = "casbin_rule"
    __table_args__ = (
        UniqueConstraint(
            "ptype", "v0", "v1", "v2", "v3", "v4", "v5", name="uq_casbin_rule"
        ),
        Index("ix_casbin_rule_ptype_v0", "ptype", "v0"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ptype: Mapped[str] = mapped_column(String(16, collation="ascii_bin"), nullable=False)
    v0: Mapped[str] = mapped_column(
        String(255, collation="ascii_bin"), default="", nullable=False
    )
    v1: Mapped[str] = mapped_column(
        String(255, collation="ascii_bin"), default="", nullable=False
    )
    v2: Mapped[str] = mapped_column(
        String(255, collation="ascii_bin"), default="", nullable=False
    )
    v3: Mapped[str] = mapped_column(
        String(255, collation="ascii_bin"), default="", nullable=False
    )
    v4: Mapped[str] = mapped_column(
        String(255, collation="ascii_bin"), default="", nullable=False
    )
    v5: Mapped[str] = mapped_column(
        String(255, collation="ascii_bin"), default="", nullable=False
    )


class PolicyRevision(Base):
    __tablename__ = "policy_revision"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    version: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow, nullable=False
    )
