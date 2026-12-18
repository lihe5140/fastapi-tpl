from dataclasses import dataclass


@dataclass(frozen=True)
class PermissionResource:
    method: str
    path: str
    name: str


# This version-controlled registry replaces a permission-resource database table.
PERMISSION_RESOURCES = (
    PermissionResource("GET", "/api/v1/admin/auth/me", "View current administrator"),
    PermissionResource("POST", "/api/v1/admin/auth/logout", "Log out administrator"),
    PermissionResource("GET", "/api/v1/admin/accounts", "List administrators"),
    PermissionResource("POST", "/api/v1/admin/accounts", "Create administrator"),
    PermissionResource(
        "PATCH", "/api/v1/admin/accounts/{account_id}/status", "Enable or disable administrator"
    ),
    PermissionResource("DELETE", "/api/v1/admin/accounts/{account_id}", "Delete administrator"),
    PermissionResource("GET", "/api/v1/admin/menus", "List menu tree"),
    PermissionResource("POST", "/api/v1/admin/menus", "Create menu"),
    PermissionResource("GET", "/api/v1/admin/menus/{menu_id}", "View menu"),
    PermissionResource("PATCH", "/api/v1/admin/menus/{menu_id}", "Update menu"),
    PermissionResource("DELETE", "/api/v1/admin/menus/{menu_id}", "Delete menu"),
    PermissionResource("GET", "/api/v1/admin/roles", "List roles"),
    PermissionResource("POST", "/api/v1/admin/roles", "Create role"),
    PermissionResource("GET", "/api/v1/admin/roles/{role_id}", "View role"),
    PermissionResource("PATCH", "/api/v1/admin/roles/{role_id}", "Update role"),
    PermissionResource("DELETE", "/api/v1/admin/roles/{role_id}", "Delete role"),
    PermissionResource("PUT", "/api/v1/admin/roles/{role_id}/bindings", "Set role members"),
    PermissionResource(
        "PUT", "/api/v1/admin/roles/{role_id}/permissions", "Set role API permissions"
    ),
    PermissionResource("GET", "/api/v1/admin/policies", "List Casbin policies"),
    PermissionResource("GET", "/api/v1/admin/policy-resources", "List permission resources"),
    PermissionResource("GET", "/api/v1/admin/logs/login", "List login audit logs"),
    PermissionResource("GET", "/api/v1/admin/logs/operation", "List operation audit logs"),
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
