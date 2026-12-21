from datetime import datetime

from sqlalchemy import BigInteger, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.time import china_now
from app.database.base import Base, table_name


class UserManagement(Base):
    __tablename__ = table_name("user_management")
    __table_args__ = {"comment": "用户内部管理信息"}

    user_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey(table_name("user_account") + ".id", ondelete="CASCADE"),
        primary_key=True,
        autoincrement=False,
        comment="用户 ID",
    )
    remark: Mapped[str | None] = mapped_column(String(500), comment="内部管理备注")
    disabled_reason: Mapped[str | None] = mapped_column(String(255), comment="当前停用原因")
    disabled_at: Mapped[datetime | None] = mapped_column(comment="当前停用时间")
    disabled_by: Mapped[int | None] = mapped_column(BigInteger, comment="停用管理员 ID")
    updated_by: Mapped[int] = mapped_column(BigInteger, comment="最后操作管理员 ID")
    created_at: Mapped[datetime] = mapped_column(default=china_now, comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        default=china_now, onupdate=china_now, comment="更新时间"
    )
