from datetime import datetime

from sqlalchemy import BigInteger, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.time import china_now
from app.database.base import Base


class RefreshRecord(Base):
    """两端各自定义账号和轮换记录外键，复用其余列。"""

    __abstract__ = True

    id: Mapped[int] = mapped_column(
        BigInteger, sort_order=-2, primary_key=True, autoincrement=True, comment="令牌记录主键 ID"
    )
    account_id: Mapped[int]
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False, comment="刷新令牌哈希值")
    token_family: Mapped[str] = mapped_column(String(36), nullable=False, comment="令牌轮换族 ID")
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, comment="令牌过期时间")
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime, comment="令牌撤销时间")
    replaced_by_id: Mapped[int | None]
    created_at: Mapped[datetime] = mapped_column(
        DateTime, sort_order=2, default=china_now, nullable=False, comment="令牌创建时间"
    )
    created_ip: Mapped[str | None] = mapped_column(
        String(45), sort_order=2, comment="创建令牌时的客户端 IP"
    )
    user_agent: Mapped[str | None] = mapped_column(
        String(512), sort_order=2, comment="创建令牌时的客户端 User-Agent"
    )
