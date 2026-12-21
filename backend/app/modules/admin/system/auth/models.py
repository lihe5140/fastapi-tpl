from sqlalchemy import (
    BigInteger,
    ForeignKey,
    Index,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import table_name
from app.modules.shared.session.models import RefreshRecord


class AdminRefreshToken(RefreshRecord):
    __tablename__ = table_name("admin_refresh_token")
    __table_args__ = (
        UniqueConstraint("token_hash", name="uq_admin_refresh_token_hash"),
        Index("ix_admin_refresh_account_family", "account_id", "token_family"),
        {"comment": "后台管理员刷新令牌"},
    )

    account_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey(table_name("admin_account") + ".id", ondelete="CASCADE"),
        sort_order=-1,
        nullable=False,
        comment="所属管理员账号 ID",
    )
    replaced_by_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey(table_name("admin_refresh_token") + ".id", ondelete="SET NULL"),
        sort_order=1,
        comment="轮换后新令牌记录 ID",
    )
