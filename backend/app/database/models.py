"""Import all mapped models for Alembic metadata discovery."""

from app.modules.admin.assets.models import Asset
from app.modules.admin.system.account.models import AdminAccount, AdminProfile
from app.modules.admin.system.auth.models import AdminRefreshToken
from app.modules.admin.system.department.models import Department
from app.modules.admin.system.menu.models import AdminMenu
from app.modules.admin.system.policy.models import AdminApiResource, CasbinRule, PolicyRevision
from app.modules.admin.system.role.models import AdminRole
from app.modules.admin.user.account.models import UserManagement
from app.modules.shared.config.models import ConfigHistory, ConfigRevision, ConfigValue
from app.modules.shared.dict.models import DictItem, DictType
from app.modules.shared.files.models import FileReference, StoredFile
from app.modules.shared.log.models import LoginLog, OperationLog
from app.modules.shared.user.account.models import (
    UserAccount,
    UserAuthIdentity,
    UserProfile,
    UserRefreshToken,
)

__all__ = [
    "Department",
    "FileReference",
    "StoredFile",
    "DictItem",
    "DictType",
    "ConfigHistory",
    "ConfigRevision",
    "ConfigValue",
    "Asset",
    "AdminAccount",
    "AdminApiResource",
    "AdminMenu",
    "AdminProfile",
    "AdminRefreshToken",
    "AdminRole",
    "CasbinRule",
    "LoginLog",
    "OperationLog",
    "PolicyRevision",
    "UserAccount",
    "UserManagement",
    "UserAuthIdentity",
    "UserProfile",
    "UserRefreshToken",
]
