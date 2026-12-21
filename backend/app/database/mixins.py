"""按需组合，历史记录没有操作人或时间时保留空值。"""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from app.core.time import china_now


class AuditMixin:
    created_at: Mapped[datetime | None] = mapped_column(
        DateTime, default=china_now, comment="创建时间"
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime, default=china_now, onupdate=china_now, comment="更新时间"
    )
    created_by: Mapped[int | None] = mapped_column(BigInteger, comment="创建管理员 ID")
    updated_by: Mapped[int | None] = mapped_column(BigInteger, comment="更新管理员 ID")


class SoftDeleteMixin:
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, comment="删除时间")
