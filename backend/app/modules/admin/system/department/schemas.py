from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

Status = Literal["active", "disabled"]


class DepartmentPatch(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    parent_id: int | None = Field(None, gt=0, description="上级部门 ID，空表示顶级")
    name: str | None = Field(None, min_length=1, max_length=64, description="部门名称")
    code: str | None = Field(
        None, max_length=64, pattern=r"^[A-Za-z0-9_-]+$", description="唯一部门编码"
    )
    leader_id: int | None = Field(None, gt=0, description="负责人账号 ID")
    phone: str | None = Field(None, max_length=32, description="联系电话")
    email: EmailStr | None = Field(None, max_length=128, description="联系邮箱")
    sort_order: int | None = Field(None, ge=0, le=999999, description="同级排序")
    status: Status | None = Field(None, description="启用状态")
    remark: str | None = Field(None, max_length=500, description="备注")

    @model_validator(mode="after")
    def validate_changes(self):
        if not self.model_fields_set or any(
            getattr(self, k) is None
            for k in self.model_fields_set & {"name", "code", "sort_order", "status"}
        ):
            raise ValueError("名称、编码、排序和状态不可为空")
        return self


class DepartmentCreate(DepartmentPatch):
    name: str = Field(min_length=1, max_length=64, description="部门名称")
    status: Status = Field("active", description="启用状态")
    sort_order: int = Field(0, ge=0, le=999999, description="同级排序")


class DepartmentOption(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int = Field(description="部门 ID")
    name: str = Field(description="部门名称")
    status: Status = Field(description="启用状态")
    children: list["DepartmentOption"] = Field(default_factory=list, description="下级部门")


class DepartmentView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int = Field(description="部门 ID")
    parent_id: int | None = Field(description="上级部门 ID")
    name: str = Field(description="部门名称")
    code: str = Field(description="部门编码")
    status: Status = Field(description="启用状态")
    leader_id: int | None = Field(description="负责人账号 ID")
    leader_name: str | None = Field(None, description="负责人账号")
    phone: str | None = Field(description="联系电话")
    email: str | None = Field(description="联系邮箱")
    sort_order: int = Field(description="同级排序")
    remark: str | None = Field(description="备注")
    member_count: int = Field(0, description="直接成员数，包含停用账号")
    children: list["DepartmentView"] = Field(default_factory=list, description="下级部门")


class Leader(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int = Field(description="管理员 ID")
    username: str = Field(description="管理员账号")
