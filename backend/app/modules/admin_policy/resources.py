from dataclasses import dataclass


@dataclass(frozen=True)
class PermissionResource:
    method: str
    path: str
    name: str


MENU_POLICY_ACTION = "MENU"


def menu_policy_path(code: str) -> str:
    """Return the Casbin resource used to grant visibility for one menu."""
    return f"/__menu__/{code}"


# This version-controlled registry replaces a permission-resource database table.
PERMISSION_RESOURCES = (
    PermissionResource("GET", "/api/v1/admin/assets", "查询资产"),
    PermissionResource("POST", "/api/v1/admin/assets", "登记资产"),
    PermissionResource(
        "POST", "/api/v1/admin/accounts/{account_id}/reset-password", "重置账号密码"
    ),
    PermissionResource(
        "DELETE", "/api/v1/admin/accounts/{account_id}/sessions", "撤销账号全部会话"
    ),
    PermissionResource("GET", "/api/v1/admin/auth/me", "查询当前管理员"),
    PermissionResource("POST", "/api/v1/admin/auth/logout", "管理员退出登录"),
    PermissionResource("GET", "/api/v1/admin/accounts", "查询管理员账号"),
    PermissionResource("POST", "/api/v1/admin/accounts", "创建管理员账号"),
    PermissionResource(
        "PATCH", "/api/v1/admin/accounts/{account_id}/status", "启用或停用管理员账号"
    ),
    PermissionResource("DELETE", "/api/v1/admin/accounts/{account_id}", "删除管理员账号"),
    PermissionResource("GET", "/api/v1/admin/menus", "查询菜单树"),
    PermissionResource("POST", "/api/v1/admin/menus", "创建菜单"),
    PermissionResource("GET", "/api/v1/admin/menus/{menu_id}", "查询菜单详情"),
    PermissionResource("PATCH", "/api/v1/admin/menus/{menu_id}", "更新菜单"),
    PermissionResource("DELETE", "/api/v1/admin/menus/{menu_id}", "删除菜单"),
    PermissionResource("GET", "/api/v1/admin/roles", "查询管理员角色"),
    PermissionResource("POST", "/api/v1/admin/roles", "创建管理员角色"),
    PermissionResource("GET", "/api/v1/admin/roles/{role_id}", "查询管理员角色详情"),
    PermissionResource("PATCH", "/api/v1/admin/roles/{role_id}", "更新管理员角色"),
    PermissionResource("DELETE", "/api/v1/admin/roles/{role_id}", "删除管理员角色"),
    PermissionResource("PUT", "/api/v1/admin/roles/{role_id}/bindings", "设置角色成员"),
    PermissionResource("PUT", "/api/v1/admin/roles/{role_id}/permissions", "设置角色 API 权限"),
    PermissionResource("GET", "/api/v1/admin/roles/{role_id}/menus", "查询角色菜单权限"),
    PermissionResource("PUT", "/api/v1/admin/roles/{role_id}/menus", "设置角色菜单权限"),
    PermissionResource("GET", "/api/v1/admin/policies", "查询 Casbin 策略"),
    PermissionResource("GET", "/api/v1/admin/policy-resources", "查询可授权 API 资源"),
    PermissionResource("GET", "/api/v1/admin/logs/login", "查询登录审计日志"),
    PermissionResource("GET", "/api/v1/admin/logs/operation", "查询操作审计日志"),
)


def keymatch_path(path: str) -> str:
    """Convert FastAPI's ``{parameter}`` route syntax to Casbin keyMatch2 syntax."""
    result = []
    index = 0
    while index < len(path):
        if path[index] == "{":
            end = path.find("}", index + 1)
            if end > index:
                result.append(":" + path[index + 1 : end])
                index = end + 1
                continue
        result.append(path[index])
        index += 1
    return "".join(result)


def resource_key(method: str, path: str) -> tuple[str, str]:
    candidate = (method.upper(), keymatch_path(path))
    if not any(
        item.method == candidate[0] and keymatch_path(item.path) == candidate[1]
        for item in PERMISSION_RESOURCES
    ):
        raise ValueError("Permission does not match a registered API resource")
    return candidate
