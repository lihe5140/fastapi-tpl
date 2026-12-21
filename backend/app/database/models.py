"""Import all mapped models for Alembic metadata discovery."""

from app.modules.admin_auth.models import AdminAccount, AdminProfile, AdminRefreshToken
from app.modules.admin_department.models import Department
from app.modules.admin_policy.models import (
    AdminApiResource,
    AdminMenu,
    AdminRole,
    CasbinRule,
    PolicyRevision,
)
from app.modules.asset.models import Asset
from app.modules.files.models import FileReference, StoredFile
from app.modules.system_config.models import ConfigHistory, ConfigRevision, ConfigValue
from app.modules.system_dict.models import DictItem, DictType
from app.modules.system_log.models import LoginLog, OperationLog
from app.modules.user_auth.models import (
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
    "UserAuthIdentity",
    "UserProfile",
    "UserRefreshToken",
]
