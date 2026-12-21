from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.time import china_now
from app.database.base import Base, table_name


class StoredFile(Base):
    __tablename__ = table_name("sys_file")
    __table_args__ = (
        UniqueConstraint("storage_name", "object_key"),
        Index("ix_file_owner", "uploader_type", "uploader_id", "status", "created_at"),
        Index("ix_file_cleanup", "status", "deleted_at"),
        {"comment": "私有文件元数据"},
    )
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, comment="文件 ID")
    file_code: Mapped[str] = mapped_column(String(64), unique=True, comment="对外文件标识")
    original_name: Mapped[str] = mapped_column(String(255), comment="原始文件名")
    object_key: Mapped[str] = mapped_column(String(255), comment="存储对象键")
    storage_type: Mapped[str] = mapped_column(String(32), comment="存储驱动")
    storage_name: Mapped[str] = mapped_column(String(64), comment="存储实例")
    extension: Mapped[str] = mapped_column(String(16), comment="扩展名")
    mime_type: Mapped[str] = mapped_column(String(128), comment="实际内容类型")
    size: Mapped[int] = mapped_column(BigInteger, comment="文件字节数")
    sha256: Mapped[str] = mapped_column(String(64), comment="文件摘要")
    category: Mapped[str] = mapped_column(String(32), index=True, comment="文件分类")
    visibility: Mapped[str] = mapped_column(String(16), default="private", comment="访问级别")
    uploader_type: Mapped[str] = mapped_column(String(16), comment="上传人类型")
    uploader_id: Mapped[int | None] = mapped_column(BigInteger, comment="上传人 ID")
    status: Mapped[str] = mapped_column(String(24), comment="文件状态")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=china_now, comment="上传时间")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=china_now, onupdate=china_now, comment="更新时间"
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, comment="回收时间")


class FileReference(Base):
    __tablename__ = table_name("sys_file_reference")
    __table_args__ = (
        UniqueConstraint("file_id", "business_type", "business_id", "field_name"),
        Index("ix_file_business", "business_type", "business_id", "field_name"),
        {"comment": "文件业务引用"},
    )
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, comment="引用 ID")
    file_id: Mapped[int] = mapped_column(
        ForeignKey(table_name("sys_file") + ".id"), comment="文件 ID"
    )
    business_type: Mapped[str] = mapped_column(String(64), comment="业务类型")
    business_id: Mapped[int] = mapped_column(BigInteger, comment="业务记录 ID")
    field_name: Mapped[str] = mapped_column(String(64), comment="引用字段")
    sort_order: Mapped[int] = mapped_column(default=0, comment="排序")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=china_now, comment="绑定时间")
