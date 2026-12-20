from datetime import datetime
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


class MenuGrant(BaseModel):
    model_config = ConfigDict(extra="forbid")
    menu_code: str = Field(description="菜单编码")
    actions: list[str] = Field(max_length=100, description="选中的操作，包含查看")


class ActionOption(BaseModel):
    code: str = Field(description="操作编码")
    name: str = Field(description="操作名称")
    disabled: bool = Field(description="超出当前管理员授权范围")
    requires: list[str] = Field(description="该操作同时授予的同菜单操作")


class PermissionNode(BaseModel):
    icon: str | None = Field(default=None, description="菜单图标")
    code: str = Field(description="菜单编码")
    name: str = Field(description="菜单名称")
    actions: list[ActionOption] = Field(description="可配置操作，目录为空")
    children: list["PermissionNode"] = Field(description="下级菜单")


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


class PolicyPage[T](BaseModel):
    items: list[T] = Field(description="当前页记录")
    total: int = Field(description="符合筛选条件的记录总数")
    page: int = Field(description="当前页码")
    page_size: int = Field(description="每页记录数")


class CasbinRuleResponse(BaseModel):
    id: int
    ptype: str
    values: list[str]


class PermissionResourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(description="权限资源 ID")
    code: str = Field(description="稳定权限编码")
    module: str = Field(description="所属模块")
    group_name: str = Field(description="资源分组")
    name: str = Field(description="资源名称")
    method: str = Field(description="HTTP 方法")
    path: str = Field(description="接口路径模板")
    status: str = Field(description="资源状态")
    description: str = Field(description="接口说明")


class SyncResult(BaseModel):
    created: int = Field(default=0, description="新增数量")
    updated: int = Field(default=0, description="更新数量")
    retired: int = Field(default=0, description="失效数量")
    revoked: int = Field(default=0, description="撤销授权数量")
