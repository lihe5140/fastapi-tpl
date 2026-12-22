from fastapi import APIRouter

from app.api.tags import ApiTag
from app.modules.admin.assets.router import router as asset_router
from app.modules.admin.dict.router import router as dictionary_router
from app.modules.admin.files.router import router as files_router
from app.modules.admin.system.account.router import router as admin_account_router
from app.modules.admin.system.auth.router import router as admin_auth_router
from app.modules.admin.system.config.mail import router as mail_router
from app.modules.admin.system.config.router import router as settings_router
from app.modules.admin.system.department.router import router as department_router
from app.modules.admin.system.log.router import router as system_log_router
from app.modules.admin.system.menu.router import router as admin_menu_router
from app.modules.admin.system.policy.router import router as admin_policy_router
from app.modules.admin.system.role.router import router as role_router
from app.modules.admin.user.account.router import router as users_router

router = APIRouter()
router.include_router(settings_router, tags=[ApiTag.SYSTEM_CONFIG])
router.include_router(dictionary_router, tags=[ApiTag.DICTIONARY])
router.include_router(asset_router, tags=[ApiTag.ASSET])
router.include_router(files_router, tags=[ApiTag.FILE])
router.include_router(mail_router, tags=[ApiTag.SYSTEM_CONFIG])
router.include_router(admin_auth_router, tags=[ApiTag.ADMIN_AUTH])
router.include_router(department_router, tags=[ApiTag.DEPARTMENT])
router.include_router(admin_account_router, tags=[ApiTag.ADMIN_ACCOUNT])
router.include_router(admin_menu_router, tags=[ApiTag.MENU])
router.include_router(role_router, tags=[ApiTag.ROLE])
router.include_router(admin_policy_router, tags=[ApiTag.ROLE])
router.include_router(system_log_router, tags=[ApiTag.AUDIT_LOG])
router.include_router(users_router, tags=[ApiTag.USER_MANAGEMENT])
