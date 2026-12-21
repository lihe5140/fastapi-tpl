from sqlalchemy import BigInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, table_name


class Equipment(Base):
    __tablename__ = table_name("equipment")
    __table_args__ = {"comment": "企业设备台账"}

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, comment="设备 ID")
    name: Mapped[str] = mapped_column(String(100), comment="设备名称")
    serial: Mapped[str] = mapped_column(String(64), unique=True, comment="设备编号")
