from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class Revision(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    revision: int = Field(ge=0, description="读取配置时的分组版本号")


class SaveGroup(Revision):
    values: dict[str, Any] = Field(description="本次变更的配置项")


class GroupInfo(BaseModel):
    code: str = Field(description="配置组编码")
    label: str = Field(description="分组名称")


class GroupDetail(GroupInfo):
    revision: int = Field(description="当前版本")
    fields: dict[str, dict] = Field(description="配置项表单定义")
    values: dict = Field(description="当前生效值")
    locked: list[str] = Field(description="部署环境锁定项")
    overridden: list[str] = Field(description="已自定义的配置项")


class HistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    revision: int = Field(description="修改后版本")
    operation: str = Field(description="变更类型")
    operator_name: str = Field(description="操作账号")
    before_value: dict = Field(description="变更前的字段值")
    after_value: dict = Field(description="变更后的字段值")
    created_at: datetime = Field(description="变更时间")


class HistoryPage(BaseModel):
    items: list[HistoryItem] = Field(description="变更记录")
    total: int = Field(description="记录总数")
    page: int = Field(description="页码")
    page_size: int = Field(description="每页记录数")
