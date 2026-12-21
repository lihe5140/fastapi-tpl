from sqlalchemy import BigInteger, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, table_name
from app.database.mixins import AuditMixin, SoftDeleteMixin


class Asset(AuditMixin, SoftDeleteMixin, Base):
    __tablename__ = table_name("asset")
    __table_args__ = (
        Index("ix_asset_live", "deleted_at", "id"),
        Index("ix_asset_department", "department_id"),
        Index("ix_asset_owner", "created_by", "deleted_at"),
        {"comment": "企业资产登记"},
    )
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, comment="资产 ID")
    name: Mapped[str] = mapped_column(String(100), comment="资产名称")
    category: Mapped[str | None] = mapped_column(String(128), comment="资产分类字典值")
    status: Mapped[str] = mapped_column(String(16), server_default="active", comment="资产状态")
    department_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey(table_name("admin_department") + ".id", ondelete="SET NULL"),
        comment="归属部门 ID",
    )
