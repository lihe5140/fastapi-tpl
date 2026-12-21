from datetime import datetime
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

from app.modules.admin.system.policy.schemas import MenuGrant


class RoleUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    remark: str | None = Field(default=None, max_length=500, description="角色备注")
    name: str | None = Field(default=None, min_length=1, max_length=64, description="角色名称")
    status: Literal["active", "disabled"] | None = Field(default=None, description="角色状态")
    permissions: list[MenuGrant] | None = Field(
        default=None, max_length=1000, description="整体替换可配置的菜单和操作，省略时保留授权"
    )


class RoleCreate(RoleUpdate):
    name: str = Field(min_length=1, max_length=64, description="角色名称")
    code: str = Field(
        default_factory=lambda: f"role_{uuid4().hex}",
        min_length=2,
        max_length=64,
        pattern=r"^[a-z][a-z0-9_]*$",
        description="稳定角色编码",
    )
    status: Literal["active", "disabled"] = Field(default="active", description="角色状态")


class RoleOption(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int = Field(description="角色 ID")
    name: str = Field(description="角色名称")


class RoleResponse(RoleOption):
    remark: str | None = Field(default=None, description="角色备注")
    code: str = Field(description="角色编码")
    status: str = Field(description="角色状态")
    created_at: datetime = Field(description="创建时间")
    member_count: int = Field(default=0, description="成员数，含停用账号")
    manageable: bool = Field(default=False, description="是否在当前管理员可管理范围内")
    permissions: list[MenuGrant] | None = Field(default=None, description="当前角色的菜单及操作")
