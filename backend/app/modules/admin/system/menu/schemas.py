from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator, model_validator

MenuType = Literal["catalog", "menu", "link"]


def _normalize_menu_name(value: str) -> str:
    normalized = value.strip()
    if not normalized:
        raise ValueError("菜单名称不能为空")
    if not any("\u4e00" <= character <= "\u9fff" for character in normalized):
        raise ValueError("菜单名称必须包含中文")
    return normalized


def _strip_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = value.strip()
    return normalized or None


def _normalize_permission_method(value: str | None) -> str | None:
    normalized = _strip_optional_text(value)
    return normalized.upper() if normalized else None


def validate_menu_target(
    menu_type: str,
    path: str | None,
    external_url: str | None,
) -> None:
    if path and (not path.startswith("/") or path.startswith("//") or "\\" in path):
        raise ValueError("路由必须是站内路径")
    if external_url:
        if not external_url.lower().startswith(("http://", "https://")):
            raise ValueError("外链必须使用 http 或 https")
        HttpUrl(external_url)
    if menu_type == "menu" and path is None:
        raise ValueError("页面菜单必须关联静态路由 path")
    if menu_type == "link" and external_url is None:
        raise ValueError("外链菜单必须填写 external_url")
    if menu_type != "link" and external_url is not None:
        raise ValueError("只有外链菜单可以填写 external_url")


class AdminMenuCreate(BaseModel):
    code: str = Field(
        min_length=1,
        max_length=64,
        pattern=r"^[A-Za-z][A-Za-z0-9_.:-]*$",
        description="稳定菜单编码；新增时建议按路由层级用点分隔，如 system.accounts",
    )
    name: str = Field(min_length=1, max_length=64, description="菜单中文显示名称")
    parent_id: int | None = Field(default=None, ge=1, description="父级菜单 ID；为空表示顶级菜单")
    path: str | None = Field(default=None, max_length=255, description="对应的前端静态路由路径")
    icon: str | None = Field(default=None, max_length=100, description="Ant Design 图标名称")
    menu_type: MenuType = Field(default="menu", description="菜单类型：目录、页面菜单或外链")
    is_visible: bool = Field(default=True, description="是否在动态菜单中显示")
    external_url: str | None = Field(default=None, max_length=512, description="外链地址")
    target: Literal["_self", "_blank"] | None = Field(default=None, description="外链打开方式")
    hide_children_in_menu: bool = Field(default=False, description="是否隐藏子菜单")
    flat_menu: bool = Field(default=False, description="是否隐藏当前项并将子菜单提升到同级")
    hide_in_breadcrumb: bool = Field(default=False, description="是否在面包屑中隐藏")
    component: str | None = Field(
        default=None,
        max_length=255,
        description="旧字段；静态路由模式不使用此字段加载页面",
        deprecated=True,
    )
    permission_path: str | None = Field(
        default=None,
        max_length=255,
        description="关联 API 路径的旧字段，不用于菜单可见性授权",
        deprecated=True,
    )
    permission_method: str | None = Field(
        default=None,
        max_length=16,
        description="关联 API 方法的旧字段，不用于菜单可见性授权",
        deprecated=True,
    )
    sort_order: int = Field(default=0, ge=0, description="同级菜单排序值，值越小越靠前")
    status: Literal["active", "disabled"] = Field(default="active", description="菜单状态")

    @field_validator("code", mode="before")
    @classmethod
    def normalize_code(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        return _normalize_menu_name(value)

    @field_validator("path", "icon", "external_url", "component", "permission_path")
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)

    @field_validator("permission_method")
    @classmethod
    def normalize_method(cls, value: str | None) -> str | None:
        return _normalize_permission_method(value)

    @model_validator(mode="after")
    def validate_menu_type_fields(self) -> "AdminMenuCreate":
        validate_menu_target(self.menu_type, self.path, self.external_url)
        if (self.permission_path is None) != (self.permission_method is None):
            raise ValueError(
                "旧 API 权限关联字段 permission_path 和 permission_method 必须同时填写"
            )
        return self


class AdminMenuUpdate(BaseModel):
    code: str | None = Field(
        default=None,
        min_length=1,
        max_length=64,
        pattern=r"^[A-Za-z][A-Za-z0-9_.:-]*$",
        description="稳定菜单编码，新增时建议按路由层级用点分隔，如 system.accounts",
    )
    name: str | None = Field(
        default=None, min_length=1, max_length=64, description="菜单中文显示名称"
    )
    parent_id: int | None = Field(default=None, ge=1, description="父级菜单 ID；为空表示顶级菜单")
    path: str | None = Field(default=None, max_length=255, description="对应的前端静态路由路径")
    icon: str | None = Field(default=None, max_length=100, description="Ant Design 图标名称")
    menu_type: MenuType | None = Field(default=None, description="菜单类型：目录、页面菜单或外链")
    is_visible: bool | None = Field(default=None, description="是否在动态菜单中显示")
    external_url: str | None = Field(default=None, max_length=512, description="外链地址")
    target: Literal["_self", "_blank"] | None = Field(default=None, description="外链打开方式")
    hide_children_in_menu: bool | None = Field(default=None, description="是否隐藏子菜单")
    flat_menu: bool | None = Field(default=None, description="是否隐藏当前项并将子菜单提升到同级")
    hide_in_breadcrumb: bool | None = Field(default=None, description="是否在面包屑中隐藏")
    component: str | None = Field(
        default=None,
        max_length=255,
        description="旧字段；静态路由模式不使用此字段加载页面",
        deprecated=True,
    )
    permission_path: str | None = Field(
        default=None,
        max_length=255,
        description="关联 API 路径的旧字段，不用于菜单可见性授权",
        deprecated=True,
    )
    permission_method: str | None = Field(
        default=None,
        max_length=16,
        description="关联 API 方法的旧字段，不用于菜单可见性授权",
        deprecated=True,
    )
    sort_order: int | None = Field(default=None, ge=0, description="同级菜单排序值")
    status: Literal["active", "disabled"] | None = Field(default=None, description="菜单状态")

    @field_validator("code", mode="before")
    @classmethod
    def normalize_code(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _normalize_menu_name(value)

    @field_validator("path", "icon", "external_url", "component", "permission_path")
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        return _strip_optional_text(value)

    @field_validator("permission_method")
    @classmethod
    def normalize_method(cls, value: str | None) -> str | None:
        return _normalize_permission_method(value)


class AdminMenuResponse(BaseModel):
    bound: bool = Field(default=False, description="菜单编码和类型已绑定业务权限")
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(description="菜单主键 ID")
    code: str = Field(description="稳定菜单编码")
    parent_id: int | None = Field(description="父级菜单 ID；为空表示顶级菜单")
    name: str = Field(description="菜单中文显示名称")
    path: str | None = Field(description="前端静态路由路径")
    icon: str | None = Field(description="Ant Design 图标名称")
    menu_type: str = Field(description="菜单类型：catalog、menu 或 link")
    is_visible: bool = Field(description="是否在动态菜单中显示")
    external_url: str | None = Field(description="外链地址")
    target: str | None = Field(description="外链打开方式")
    hide_children_in_menu: bool = Field(description="是否隐藏子菜单")
    flat_menu: bool = Field(description="是否隐藏当前项并将子菜单提升到同级")
    hide_in_breadcrumb: bool = Field(description="是否在面包屑中隐藏")
    component: str | None = Field(description="旧字段；静态路由模式不使用")
    permission_path: str | None = Field(description="旧 API 权限关联字段")
    permission_method: str | None = Field(description="旧 API 权限关联字段")
    sort_order: int = Field(description="同级菜单排序值，值越小越靠前")
    status: str = Field(description="菜单状态：active 启用，disabled 禁用")
    created_at: datetime = Field(description="创建时间")
    updated_at: datetime = Field(description="最后更新时间")
    children: list["AdminMenuResponse"] = Field(default_factory=list, description="子菜单")


class ProMenuItem(BaseModel):
    """当前管理员可见的 ProLayout 菜单项。"""

    model_config = ConfigDict(populate_by_name=True)

    code: str = Field(description="与静态路由对应的菜单编码")
    name: str = Field(description="菜单显示名称")
    path: str | None = Field(default=None, description="静态路由路径或外链地址")
    icon: str | None = Field(default=None, description="Ant Design 图标名称")
    target: str | None = Field(default=None, description="链接打开方式")
    hide_children_in_menu: bool = Field(
        default=False,
        serialization_alias="hideChildrenInMenu",
        description="是否隐藏子菜单",
    )
    flat_menu: bool = Field(
        default=False,
        serialization_alias="flatMenu",
        description="是否隐藏当前项并将子菜单提升到同级",
    )
    hide_in_breadcrumb: bool = Field(
        default=False,
        serialization_alias="hideInBreadcrumb",
        description="是否在面包屑中隐藏",
    )
    children: list["ProMenuItem"] = Field(default_factory=list, description="子菜单")


AdminMenuResponse.model_rebuild()
ProMenuItem.model_rebuild()
