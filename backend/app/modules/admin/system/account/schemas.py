from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.modules.admin.system.department.schemas import DepartmentOption


class AdminUpdate(BaseModel):
    department_id: int | None = Field(None, gt=0, description="所属部门，省略保留原值，传空移出")
    model_config = ConfigDict(extra="forbid")
    email: str | None = Field(default=None, max_length=128, description="邮箱")
    mobile: str | None = Field(default=None, max_length=32, description="手机号")
    role_id: int | None = Field(default=None, gt=0, description="所属角色 ID，省略时不变")
    status: Literal["active", "disabled"] | None = Field(default=None, description="账号状态")


class AdminCreate(AdminUpdate):
    role_id: int = Field(gt=0, description="唯一所属角色 ID")
    status: Literal["active", "disabled"] = Field(default="active", description="账号状态")
    username: str = Field(min_length=1, max_length=64, description="管理员账号")
    password: str = Field(min_length=8, max_length=256, description="首次登录后必须修改的初始密码")


class AdminStatusUpdate(BaseModel):
    status: str = Field(pattern=r"^(active|disabled)$")


class AdminAccountResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str | None
    mobile: str | None
    status: str
    role_id: int | None = Field(default=None, description="所属角色 ID")
    role_name: str | None = Field(default=None, description="所属角色名称")
    department_id: int | None = Field(None, description="所属部门 ID")
    department_path: str | None = Field(None, description="完整部门路径")
    manageable: bool = Field(default=False, description="当前管理员能否管理该账号")
    last_login_at: datetime | None
    created_at: datetime


class AdminAccountPage(BaseModel):
    department_options: list[DepartmentOption] = Field(description="用于成员筛选的部门树")
    items: list[AdminAccountResponse]
    total: int
    page: int
    page_size: int
