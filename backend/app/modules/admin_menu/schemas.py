from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def _strip_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = value.strip()
    return normalized or None


def _normalize_permission_method(value: str | None) -> str | None:
    normalized = _strip_optional_text(value)
    return normalized.upper() if normalized else None


class AdminMenuCreate(BaseModel):
    name: str = Field(min_length=1, max_length=64, description="菜单名称")
    parent_id: int | None = Field(
        default=None, ge=1, description="父级菜单 ID；为空表示顶级菜单"
    )
    path: str | None = Field(default=None, max_length=255, description="前端路由路径")
    component: str | None = Field(
        default=None, max_length=255, description="前端页面组件路径"
    )
    permission_path: str | None = Field(
        default=None, max_length=255, description="关联的 API 权限路径"
    )
    permission_method: str | None = Field(
        default=None, max_length=16, description="关联的 API HTTP 方法"
    )
    sort_order: int = Field(
        default=0, ge=0, description="同级菜单排序值，值越小越靠前"
    )
    status: Literal["active", "disabled"] = Field(default="active", description="菜单状态")

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("菜单名称不能为空")
        return normalized

    @field_validator("path", "component", "permission_path")
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)

    @field_validator("permission_method")
    @classmethod
    def normalize_method(cls, value: str | None) -> str | None:
        return _normalize_permission_method(value)

    @model_validator(mode="after")
    def validate_permission_pair(self) -> "AdminMenuCreate":
        if (self.permission_path is None) != (self.permission_method is None):
            raise ValueError(
                "关联 API 权限时，permission_path 和 permission_method 必须同时填写"
            )
        return self


class AdminMenuUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=64, description="菜单名称")
    parent_id: int | None = Field(
        default=None, ge=1, description="父级菜单 ID；为空表示顶级菜单"
    )
    path: str | None = Field(default=None, max_length=255, description="前端路由路径")
    component: str | None = Field(
        default=None, max_length=255, description="前端页面组件路径"
    )
    permission_path: str | None = Field(
        default=None, max_length=255, description="关联的 API 权限路径"
    )
    permission_method: str | None = Field(
        default=None, max_length=16, description="关联的 API HTTP 方法"
    )
    sort_order: int | None = Field(
        default=None, ge=0, description="同级菜单排序值，值越小越靠前"
    )
    status: Literal["active", "disabled"] | None = Field(default=None, description="菜单状态")

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        if not normalized:
            raise ValueError("菜单名称不能为空")
        return normalized

    @field_validator("path", "component", "permission_path")
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)

    @field_validator("permission_method")
    @classmethod
    def normalize_method(cls, value: str | None) -> str | None:
        return _normalize_permission_method(value)


class AdminMenuResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(description="菜单主键 ID")
    parent_id: int | None = Field(description="父级菜单 ID；为空表示顶级菜单")
    name: str = Field(description="菜单名称")
    path: str | None = Field(description="前端路由路径")
    component: str | None = Field(description="前端页面组件路径")
    permission_path: str | None = Field(description="关联的 API 权限路径")
    permission_method: str | None = Field(description="关联的 API HTTP 方法")
    sort_order: int = Field(description="同级菜单排序值，值越小越靠前")
    status: str = Field(description="菜单状态：active 启用，disabled 禁用")
    created_at: datetime = Field(description="创建时间")
    updated_at: datetime = Field(description="最后更新时间")
    children: list["AdminMenuResponse"] = Field(default_factory=list, description="子菜单")


AdminMenuResponse.model_rebuild()
