from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class RoleCreate(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    code: str = Field(min_length=2, max_length=64, pattern=r"^[a-z][a-z0-9_]*$")


class RoleUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=64)
    status: str | None = Field(default=None, pattern=r"^(active|disabled)$")


class RoleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    code: str
    status: str
    created_at: datetime


class RoleBindingsUpdate(BaseModel):
    admin_ids: list[int] = Field(max_length=1000)


class PermissionGrant(BaseModel):
    method: str
    path: str

    @field_validator("method")
    @classmethod
    def normalize_method(cls, value: str) -> str:
        return value.upper()


class RolePermissionsUpdate(BaseModel):
    permissions: list[PermissionGrant] = Field(max_length=1000)


class RoleMenusUpdate(BaseModel):
    menu_codes: list[str] = Field(
        max_length=1000,
        description="该角色可见的菜单编码；提交后整体替换已有菜单授权",
    )


class RoleMenusResponse(BaseModel):
    role_id: int = Field(description="角色 ID")
    role_code: str = Field(description="角色编码")
    menu_codes: list[str] = Field(description="该角色已授权的菜单编码")


class CasbinRuleResponse(BaseModel):
    id: int
    ptype: str
    values: list[str]


class PermissionResourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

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
