from datetime import datetime

from sqlalchemy import BigInteger, Computed, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.time import china_now
from app.database.base import Base, table_name


class Department(Base):
    __tablename__ = table_name("admin_department")
    __table_args__ = (
        UniqueConstraint("parent_key", "name", name="uq_department_sibling_name"),
        {"comment": "管理员部门"},
    )
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, comment="部门 ID")
    parent_id: Mapped[int | None] = mapped_column(
        ForeignKey(table_name("admin_department") + ".id"), index=True, comment="上级部门 ID"
    )
    parent_key: Mapped[int] = mapped_column(
        BigInteger,
        Computed("IFNULL(parent_id, 0)", persisted=True),
        comment="同级唯一约束用父级键，顶级为零",
    )
    name: Mapped[str] = mapped_column(String(64), comment="部门名称")
    code: Mapped[str] = mapped_column(String(64), unique=True, comment="全局唯一部门编码")
    leader_id: Mapped[int | None] = mapped_column(
        ForeignKey(table_name("admin_account") + ".id"), index=True, comment="负责人账号 ID"
    )
    phone: Mapped[str | None] = mapped_column(String(32), comment="联系电话")
    email: Mapped[str | None] = mapped_column(String(128), comment="联系邮箱")
    sort_order: Mapped[int] = mapped_column(default=0, comment="同级排序")
    status: Mapped[str] = mapped_column(String(16), default="active", comment="部门状态")
    remark: Mapped[str | None] = mapped_column(String(500), comment="备注")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=china_now, comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=china_now, onupdate=china_now, comment="更新时间"
    )
