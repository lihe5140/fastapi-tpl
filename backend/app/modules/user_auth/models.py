from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.time import china_now
from app.database.base import Base


class UserAccount(Base):
    __tablename__ = "user_account"
    __table_args__ = (
        UniqueConstraint("mobile", name="uq_user_account_mobile"),
        UniqueConstraint("email", name="uq_user_account_email"),
        {"comment": "用户账号"},
    )

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True, comment="用户主键 ID"
    )
    mobile: Mapped[str | None] = mapped_column(String(32), comment="用户手机号")
    email: Mapped[str | None] = mapped_column(String(128), comment="用户邮箱")
    status: Mapped[str] = mapped_column(
        String(16),
        default="active",
        nullable=False,
        comment="账号状态：active 启用，disabled 禁用",
    )
    session_version: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", comment="客户端会话版本"
    )
    must_change_password: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="0", comment="是否必须修改密码"
    )
    password_changed_at: Mapped[datetime | None] = mapped_column(
        DateTime, comment="最近设置密码时间"
    )
    registered_at: Mapped[datetime] = mapped_column(
        DateTime, default=china_now, nullable=False, comment="用户注册时间"
    )
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime, comment="最近一次登录时间")
    last_login_ip: Mapped[str | None] = mapped_column(String(45), comment="最近一次登录 IP 地址")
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


class UserAuthIdentity(Base):
    __tablename__ = "user_auth_identity"
    __table_args__ = (
        UniqueConstraint(
            "identity_type", "identifier", name="uq_user_auth_identity_type_identifier"
        ),
        Index("ix_user_auth_identity_user_id", "user_id"),
        {"comment": "用户登录身份凭据"},
    )

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True, comment="身份记录主键 ID"
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("user_account.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属用户账号 ID",
    )
    identity_type: Mapped[str] = mapped_column(
        String(32), nullable=False, comment="身份类型，例如邮箱、手机号"
    )
    identifier: Mapped[str] = mapped_column(String(191), nullable=False, comment="登录标识值")
    credential_hash: Mapped[str | None] = mapped_column(String(255), comment="身份凭据哈希值")
    provider: Mapped[str | None] = mapped_column(String(32), comment="身份认证提供方")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=china_now, nullable=False, comment="身份记录创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=china_now,
        onupdate=china_now,
        nullable=False,
        comment="身份记录最后更新时间",
    )


class UserProfile(Base):
    __tablename__ = "user_profile"
    __table_args__ = (
        UniqueConstraint("user_id", name="uq_user_profile_user_id"),
        {"comment": "用户资料"},
    )

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True, comment="资料主键 ID"
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("user_account.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属用户账号 ID",
    )
    nickname: Mapped[str | None] = mapped_column(String(64), comment="用户昵称")
    avatar: Mapped[str | None] = mapped_column(String(512), comment="用户头像地址")
    gender: Mapped[int | None] = mapped_column(comment="用户性别编码")
    birthday: Mapped[date | None] = mapped_column(comment="用户出生日期")
    signature: Mapped[str | None] = mapped_column(String(255), comment="用户个性签名")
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


class UserRefreshToken(Base):
    __tablename__ = "user_refresh_token"
    __table_args__ = (
        UniqueConstraint("token_hash", name="uq_user_refresh_token_hash"),
        Index("ix_user_refresh_account_family", "account_id", "token_family"),
        {"comment": "用户刷新令牌"},
    )

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True, comment="令牌记录主键 ID"
    )
    account_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("user_account.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属用户账号 ID",
    )
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, comment="刷新令牌哈希值")
    token_family: Mapped[str] = mapped_column(String(36), nullable=False, comment="令牌轮换族 ID")
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, comment="令牌过期时间")
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, comment="令牌撤销时间")
    replaced_by_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("user_refresh_token.id", ondelete="SET NULL"),
        comment="轮换后新令牌记录 ID",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=china_now, nullable=False, comment="令牌创建时间"
    )
    created_ip: Mapped[str | None] = mapped_column(String(45), comment="创建令牌时的客户端 IP")
    user_agent: Mapped[str | None] = mapped_column(
        String(512), comment="创建令牌时的客户端 User-Agent"
    )
