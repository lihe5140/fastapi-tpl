from sqlalchemy import BigInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, table_name


class Asset(Base):
    __tablename__ = table_name("asset")
    __table_args__ = {"comment": "企业资产登记"}

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, comment="资产 ID")
    name: Mapped[str] = mapped_column(String(100), comment="资产名称")
