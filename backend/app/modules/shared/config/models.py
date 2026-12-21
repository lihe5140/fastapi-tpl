from datetime import datetime
from typing import Any

from sqlalchemy import JSON, BigInteger, DateTime, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.time import china_now
from app.database.base import Base, table_name


class ConfigValue(Base):
    __tablename__ = table_name("sys_config")
    __table_args__ = {"comment": "企业运行参数覆盖值"}

    config_key: Mapped[str] = mapped_column(String(128), primary_key=True, comment="分组.字段")
    group_code: Mapped[str] = mapped_column(String(48), index=True, comment="配置组编码")
    config_value: Mapped[Any] = mapped_column(JSON, nullable=False, comment="配置值")
    updated_by: Mapped[int] = mapped_column(BigInteger, comment="最后修改管理员 ID")
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=china_now, comment="更新时间")


class ConfigRevision(Base):
    __tablename__ = table_name("sys_config_revision")
    __table_args__ = {"comment": "配置组并发版本"}

    group_code: Mapped[str] = mapped_column(String(48), primary_key=True, comment="配置组编码")
    version: Mapped[int] = mapped_column(BigInteger, default=0, comment="当前版本号")


class ConfigHistory(Base):
    __tablename__ = table_name("sys_config_history")
    __table_args__ = (
        UniqueConstraint("group_code", "revision", name="uq_config_group_revision"),
        {"comment": "配置组变更历史"},
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, comment="变更记录 ID")
    group_code: Mapped[str] = mapped_column(String(48), comment="配置组编码")
    revision: Mapped[int] = mapped_column(BigInteger, comment="变更后版本号")
    operation: Mapped[str] = mapped_column(String(16), comment="保存或恢复默认值")
    before_value: Mapped[dict] = mapped_column(JSON, comment="修改前的变更字段")
    after_value: Mapped[dict] = mapped_column(JSON, comment="修改后的变更字段")
    operator_id: Mapped[int] = mapped_column(BigInteger, comment="操作管理员 ID")
    operator_name: Mapped[str] = mapped_column(String(64), comment="操作账号")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=china_now, comment="修改时间")
