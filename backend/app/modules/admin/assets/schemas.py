from datetime import date, datetime
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.pagination import PageQuery, PageResult
from app.core.time import CHINA_TIME

AssetStatus = Literal["active", "disabled"]


class AssetQuery(PageQuery):
    name: str = Field("", max_length=100, description="资产名称关键字")
    category: str | None = Field(None, max_length=128, description="资产分类")
    status: AssetStatus | None = Field(None, description="资产状态")
    department_id: int | None = Field(None, gt=0, description="归属部门 ID")
    created_from: date | None = Field(None, description="创建起始日期（北京时间）")
    created_to: date | None = Field(None, description="创建截止日期（北京时间）")
    sort_by: Literal["id", "name", "created_at", "updated_at"] = Field("id", description="排序字段")

    @model_validator(mode="after")
    def dates(self) -> Self:
        if self.created_from and self.created_to and self.created_from > self.created_to:
            raise ValueError("起始日期不得晚于截止日期")
        return self


class AssetCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    name: str = Field(min_length=1, max_length=100, description="资产名称")
    department_id: int | None = Field(None, gt=0, description="归属部门 ID，空值清除")
    category: str | None = Field(
        None, min_length=1, max_length=128, description="资产分类字典值，空值清除"
    )
    file_code: str | None = Field(
        None, min_length=1, max_length=64, description="本人文件标识，空值解绑"
    )


class AssetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int = Field(description="资产 ID")
    name: str = Field(description="资产名称")
    status: AssetStatus = Field(description="资产状态")
    department_id: int | None = Field(description="归属部门 ID")
    category: str | None = Field(description="资产分类字典值")
    created_at: datetime | None = Field(description="创建时间")
    updated_at: datetime | None = Field(description="更新时间")

    @field_validator("created_at", "updated_at")
    @classmethod
    def local_time(cls, value: datetime | None) -> datetime | None:
        return value.replace(tzinfo=CHINA_TIME) if value and not value.tzinfo else value


class AssetDetail(AssetResponse):
    has_attachment: bool = Field(False, description="是否关联附件")
    file_code: str | None = Field(None, description="本人可访问的文件标识")
    filename: str | None = Field(None, description="本人附件名称")


class AssetPage(PageResult[AssetResponse]):
    can_create: bool = Field(description="当前管理员能否登记资产")


class AssetStatusChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ids: list[Annotated[int, Field(gt=0)]] = Field(
        min_length=1, max_length=100, description="资产 ID，每批最多 100 条"
    )
    status: AssetStatus = Field(description="目标状态")
