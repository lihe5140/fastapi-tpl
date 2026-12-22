from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Index, String, Text
from sqlalchemy.dialects.mysql import JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.core.time import china_now
from app.database.base import Base, table_name


class LoginLog(Base):
    __tablename__ = table_name("sys_login_log")
    __table_args__ = (
        Index("ix_sys_login_account_created", "account_type", "account_id", "created_at"),
        Index("ix_sys_login_created_at", "created_at"),
        {"comment": "登录审计日志"},
    )

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True, comment="登录日志主键 ID"
    )
    account_type: Mapped[str] = mapped_column(
        String(16), nullable=False, comment="账号类型：admin 管理员，user 用户"
    )
    account_id: Mapped[int | None] = mapped_column(BigInteger, comment="关联账号 ID")
    username: Mapped[str] = mapped_column(
        String(191), nullable=False, comment="登录时使用的账号标识"
    )
    login_type: Mapped[str] = mapped_column(String(32), nullable=False, comment="登录方式")
    event_type: Mapped[str] = mapped_column(String(32), nullable=False, comment="登录事件类型")
    status: Mapped[str] = mapped_column(String(16), nullable=False, comment="登录结果状态")
    fail_reason: Mapped[str | None] = mapped_column(String(255), comment="登录失败原因")
    ip: Mapped[str | None] = mapped_column(String(45), comment="客户端 IP 地址")
    user_agent: Mapped[str | None] = mapped_column(String(512), comment="客户端 User-Agent")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=china_now, nullable=False, comment="登录事件发生时间"
    )


class OperationLog(Base):
    __tablename__ = table_name("sys_operation_log")
    __table_args__ = (
        Index("ix_sys_operation_account_created", "account_type", "account_id", "created_at"),
        Index("ix_sys_operation_created_at", "created_at"),
        Index("ix_operation_request_id", "request_id"),
        Index("ix_operation_module_business", "module", "business_id"),
        {"comment": "后台操作审计日志"},
    )

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True, comment="操作日志主键 ID"
    )
    account_type: Mapped[str] = mapped_column(
        String(16), nullable=False, comment="操作账号类型：admin 管理员，user 用户"
    )
    account_id: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="操作账号 ID")
    username: Mapped[str] = mapped_column(String(64), nullable=False, comment="操作账号名称")
    module: Mapped[str] = mapped_column(String(64), nullable=False, comment="业务模块名称")
    operation: Mapped[str] = mapped_column(String(64), nullable=False, comment="操作类型")
    description: Mapped[str | None] = mapped_column(String(255), comment="操作说明")
    request_method: Mapped[str] = mapped_column(String(16), nullable=False, comment="HTTP 请求方法")
    request_path: Mapped[str] = mapped_column(String(512), nullable=False, comment="HTTP 请求路径")
    request_id: Mapped[str | None] = mapped_column(String(64), comment="请求追踪 ID")
    business_id: Mapped[str | None] = mapped_column(String(64), comment="业务对象标识")
    request_body: Mapped[dict | None] = mapped_column(
        JSON(none_as_null=True), comment="脱敏请求载荷"
    )
    changes: Mapped[dict | None] = mapped_column(JSON(none_as_null=True), comment="脱敏字段变更")
    request_params: Mapped[dict | None] = mapped_column(JSON, comment="请求参数摘要")
    response_status: Mapped[int] = mapped_column(nullable=False, comment="HTTP 响应状态码")
    ip: Mapped[str | None] = mapped_column(String(45), comment="客户端 IP 地址")
    user_agent: Mapped[str | None] = mapped_column(String(512), comment="客户端 User-Agent")
    duration_ms: Mapped[int] = mapped_column(nullable=False, comment="请求处理耗时，单位毫秒")
    result: Mapped[str] = mapped_column(String(16), nullable=False, comment="操作结果")
    error_message: Mapped[str | None] = mapped_column(Text, comment="错误信息")
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=china_now, nullable=False, comment="操作发生时间"
    )
