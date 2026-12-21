from app.modules.admin.assets.permissions import ACTIONS as ASSETS
from app.modules.admin.dict.permissions import ACTIONS as DICTIONARIES
from app.modules.admin.files.permissions import ACTIONS as FILES
from app.modules.admin.system.account.permissions import ACTIONS as ACCOUNTS
from app.modules.admin.system.config.permissions import ACTIONS as CONFIG
from app.modules.admin.system.department.permissions import ACTIONS as DEPARTMENTS
from app.modules.admin.system.log.permissions import ACTIONS as LOGS
from app.modules.admin.system.menu.permissions import ACTIONS as MENUS
from app.modules.admin.system.policy.permissions import ACTIONS as POLICIES
from app.modules.admin.system.role.permissions import ACTIONS as ROLES
from app.modules.admin.user.account.permissions import ACTIONS as USERS

BASE_APIS = {"system.auth.me", "system.auth.logout"}
PROTECTED_CATALOGS = {"system", "logs", "developer", "settings", "files", "users"}

ACTIONS: dict[str, dict[str, tuple[str, ...]]] = {}
for module in (
    ACCOUNTS,
    DEPARTMENTS,
    CONFIG,
    DICTIONARIES,
    MENUS,
    ASSETS,
    FILES,
    USERS,
    LOGS,
    ROLES,
    POLICIES,
):
    for menu, actions in module.items():
        if menu in ACTIONS:
            raise ValueError(f"重复的菜单动作定义 {menu}")
        ACTIONS[menu] = actions
