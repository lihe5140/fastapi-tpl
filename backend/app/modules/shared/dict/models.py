from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.time import china_now
from app.database.base import Base, table_name


class DictionaryBase(Base):
    __abstract__ = True
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, comment="主键")
    is_builtin: Mapped[bool] = mapped_column(default=False, comment="是否内置")
    status: Mapped[str] = mapped_column(String(16), comment="启用状态")
    sort_order: Mapped[int] = mapped_column(comment="排序值")
    remark: Mapped[str] = mapped_column(String(255), comment="备注")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=china_now, comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=china_now, onupdate=china_now, comment="更新时间"
    )


class DictType(DictionaryBase):
    __tablename__ = table_name("sys_dict_type")
    __table_args__ = {"comment": "字典类型"}
    name: Mapped[str] = mapped_column(String(64), comment="字典名称")
    code: Mapped[str] = mapped_column(String(64), unique=True, comment="字典编码")
    value_type: Mapped[str] = mapped_column(String(16), comment="值类型")


class DictItem(DictionaryBase):
    __tablename__ = table_name("sys_dict_item")
    __table_args__ = (UniqueConstraint("dict_type_id", "value"), {"comment": "字典项"})
    dict_type_id: Mapped[int] = mapped_column(
        ForeignKey(table_name("sys_dict_type") + ".id"), comment="字典类型 ID"
    )
    label: Mapped[str] = mapped_column(String(64), comment="显示名称")
    value: Mapped[str] = mapped_column(String(128), comment="实际值")
    color: Mapped[str] = mapped_column(String(16), comment="标签颜色")
    icon: Mapped[str] = mapped_column(String(64), comment="图标")
    is_default: Mapped[bool] = mapped_column(comment="是否默认")
