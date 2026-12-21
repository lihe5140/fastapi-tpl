from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class FileInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    file_code: str = Field(description="文件标识")
    original_name: str = Field(description="文件名称")
    size: int = Field(description="文件字节数")
    extension: str = Field(description="扩展名")
    mime_type: str = Field(description="文件格式")
    category: str = Field(description="文件分类")
    storage_name: str = Field(description="存储实例")
    storage_type: str = Field(description="存储驱动")
    status: str = Field(description="文件状态")
    uploader_id: int = Field(description="上传人 ID")
    created_at: datetime = Field(description="上传时间")
    deleted_at: datetime | None = Field(description="移入回收站时间")


class Detail(FileInfo):
    sha256: str = Field(description="文件摘要")


class Page(BaseModel):
    items: list[FileInfo] = Field(description="文件列表")
    total: int = Field(description="符合条件的文件数")
    retention_days: int = Field(description="回收站保留天数")
    uploader: str = Field(description="本人账号")


class Filters(BaseModel):
    name: str = Field("", max_length=255, description="文件名搜索")
    category: str = Field("", max_length=32, description="文件分类")
    storage_name: str = Field("", max_length=64, description="存储实例")
    start: datetime | None = Field(None, description="起始上传时间（中国时间）")
    end: datetime | None = Field(None, description="结束上传时间（中国时间）")
    page: int = Field(1, ge=1, description="页码")
    page_size: int = Field(20, ge=1, le=100, description="每页记录数")
