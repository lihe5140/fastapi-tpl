from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.time import china_now
from app.database.base import Base, table_name


class AdminAccount(Base):
    __tablename__ = table_name("admin_account")
    __table_args__ = (
        UniqueConstraint("username", name="uq_admin_account_username"),
        {"comment": "后台管理员账号"},
    )

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True, comment="管理员主键 ID"
    )
    username: Mapped[str] = mapped_column(String(64), nullable=False, comment="管理员登录名")
    password_hash: Mapped[str] = mapped_column(
        String(255), nullable=False, comment="管理员密码哈希值"
    )
    email: Mapped[str | None] = mapped_column(String(128), comment="管理员邮箱")
    mobile: Mapped[str | None] = mapped_column(String(32), comment="管理员手机号")
    status: Mapped[str] = mapped_column(
        String(16),
        default="active",
        nullable=False,
        comment="账号状态：active 启用，disabled 禁用",
    )
    session_version: Mapped[int] = mapped_column(
        Integer, server_default="0", nullable=False, comment="管理员会话版本"
    )
    must_change_password: Mapped[bool] = mapped_column(
        Boolean, server_default="0", nullable=False, comment="下次登录必须更改密码"
    )
    password_changed_at: Mapped[datetime | None] = mapped_column(
        DateTime, comment="最近一次修改密码的时间"
    )
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime, comment="最近一次登录时间")
    last_login_ip: Mapped[str | None] = mapped_column(String(45), comment="最近一次登录 IP 地址")
    failed_login_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False, comment="连续登录失败次数"
    )
    locked_until: Mapped[datetime | None] = mapped_column(DateTime, comment="账号锁定截止时间")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=china_now, nullable=False, comment="账号创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=china_now,
        onupdate=china_now,
        nullable=False,
        comment="账号最后更新时间",
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime, comment="软删除时间；为空表示未删除"
    )


class AdminProfile(Base):
    __tablename__ = table_name("admin_profile")
    __table_args__ = (
        UniqueConstraint("admin_id", name="uq_admin_profile_admin_id"),
        {"comment": "后台管理员资料"},
    )

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True, comment="资料主键 ID"
    )
    admin_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey(table_name("admin_account") + ".id", ondelete="CASCADE"),
        nullable=False,
        comment="关联的管理员账号 ID",
    )
    real_name: Mapped[str | None] = mapped_column(String(64), comment="管理员真实姓名")
    department_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey(table_name("admin_department") + ".id"),
        index=True,
        nullable=True,
        comment="所属部门 ID",
    )
    bio: Mapped[str | None] = mapped_column(String(500), comment="个人简介")
    position: Mapped[str | None] = mapped_column(String(64), comment="管理员岗位")
    avatar: Mapped[str | None] = mapped_column(String(512), comment="管理员头像地址")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=china_now, nullable=False, comment="资料创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=china_now,
        onupdate=china_now,
        nullable=False,
        comment="资料最后更新时间",
    )
