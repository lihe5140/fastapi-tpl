from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Code = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]{0,63}$")]
Name = Annotated[str, Field(min_length=1, max_length=64)]
Status = Literal["active", "disabled"]


class Input(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, strict=True, from_attributes=True
    )


class Common(Input):
    status: Status = Field("active", description="启用状态")
    sort_order: int = Field(0, ge=0, le=999999, description="排序值")
    remark: str = Field("", max_length=255, description="备注")


class TypeCreate(Common):
    name: Name = Field(description="字典名称")
    code: Code = Field(description="唯一字典编码")
    value_type: Literal["string", "integer"] = Field("string", description="值类型")


class ItemCreate(Common):
    dict_type_id: int = Field(gt=0, description="字典类型 ID")
    label: Name = Field(description="显示名称")
    value: str | int = Field(description="实际值")
    color: str = Field("", pattern="^(#[a-fA-F0-9]{6})?$", description="标签颜色")
    icon: str = Field("", pattern="^[a-zA-Z0-9_-]{0,64}$", description="图标编码")
    is_default: bool = Field(False, description="是否默认")


class Patch(Input):
    status: Status | None = Field(None, description="启用状态")
    sort_order: int | None = Field(None, ge=0, le=999999, description="排序值")
    remark: str | None = Field(None, max_length=255, description="备注")

    @model_validator(mode="after")
    def check_changes(self):
        if not self.model_fields_set or None in self.model_dump(exclude_unset=True).values():
            raise ValueError("请提供非空修改项")
        return self


class TypePatch(Patch):
    name: Name | None = Field(None, description="字典名称")


class ItemPatch(Patch):
    label: Name | None = Field(None, description="显示名称")
    color: str | None = Field(None, pattern="^(#[a-fA-F0-9]{6})?$", description="标签颜色")
    icon: str | None = Field(None, pattern="^[a-zA-Z0-9_-]{0,64}$", description="图标编码")
    is_default: bool | None = Field(None, description="是否默认")


class Record(Input):
    id: int = Field(description="主键")
    is_builtin: bool = Field(description="是否内置")
    created_at: datetime = Field(description="创建时间")
    updated_at: datetime = Field(description="更新时间")


class TypeRead(TypeCreate, Record):
    pass


class ItemRead(ItemCreate, Record):
    pass


class Batch(Input):
    codes: list[Code] = Field(min_length=1, max_length=50, description="字典编码列表")


class Option(Input):
    label: str = Field(description="显示名称")
    value: int | str = Field(description="实际值")
    color: str = Field(description="标签颜色")
    icon: str = Field(description="图标编码")
    is_default: bool = Field(description="是否默认")
