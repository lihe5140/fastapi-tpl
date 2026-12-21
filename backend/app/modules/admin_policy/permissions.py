from app.modules.admin_account.permissions import ACTIONS as ACCOUNTS
from app.modules.admin_department.permissions import ACTIONS as DEPARTMENTS
from app.modules.admin_menu.permissions import ACTIONS as MENUS
from app.modules.asset.permissions import ACTIONS as ASSETS
from app.modules.files.permissions import ACTIONS as FILES
from app.modules.system_config.permissions import ACTIONS as CONFIG
from app.modules.system_dict.permissions import ACTIONS as DICTIONARIES
from app.modules.system_log.permissions import ACTIONS as LOGS
from app.modules.user_management.permissions import ACTIONS as USERS

BASE_APIS = {"system.auth.me", "system.auth.logout"}
PROTECTED_CATALOGS = {"admin.permissions", "settings", "files", "users"}
ACTIONS: dict[str, dict[str, tuple[str, ...]]] = {
    **ACCOUNTS,
    **DEPARTMENTS,
    **CONFIG,
    **DICTIONARIES,
    **MENUS,
    **ASSETS,
    **FILES,
    **USERS,
    **LOGS,
    "admin.roles": {
        "view": ("查看", "system.role.list", "system.role.detail"),
        "create": ("新增", "system.role.create"),
        "edit": ("编辑", "system.role.update"),
        "grant": ("配置权限", "system.role.grant"),
        "delete": ("删除", "system.role.delete"),
    },
    "admin.api_resources": {
        "view": ("查看", "system.policy.resources"),
        "roles": ("查看关联角色", "system.policy.resource_roles"),
        "sync": ("同步资源", "system.policy.sync"),
    },
    "admin.policies": {"view": ("查看", "system.policy.list")},
}
