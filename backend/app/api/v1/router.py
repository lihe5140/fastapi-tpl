from fastapi import APIRouter

from app.api.v1.health import router as health_router
from app.modules.admin_account.router import router as admin_account_router
from app.modules.admin_auth.router import router as admin_auth_router
from app.modules.admin_department.router import router as department_router
from app.modules.admin_menu.router import router as admin_menu_router
from app.modules.admin_policy.router import router as admin_policy_router
from app.modules.asset.router import router as asset_router
from app.modules.files.router import router as files_router
from app.modules.mail.router import router as mail_router
from app.modules.system_config.router import router as settings_router
from app.modules.system_dict.router import router as dictionary_router
from app.modules.system_log.router import router as system_log_router
from app.modules.user_auth.router import profile_router as user_profile_router
from app.modules.user_auth.router import router as user_auth_router
from app.modules.user_management.router import router as users_router

router = APIRouter()
router.include_router(health_router)
router.include_router(settings_router, prefix="/api/v1")
router.include_router(dictionary_router, prefix="/api/v1")
router.include_router(asset_router, prefix="/api/v1")
router.include_router(files_router, prefix="/api/v1")
router.include_router(mail_router, prefix="/api/v1")
router.include_router(admin_auth_router, prefix="/api/v1")
router.include_router(department_router, prefix="/api/v1")
router.include_router(admin_account_router, prefix="/api/v1")
router.include_router(admin_menu_router, prefix="/api/v1")
router.include_router(admin_policy_router, prefix="/api/v1")
router.include_router(system_log_router, prefix="/api/v1")
router.include_router(user_auth_router, prefix="/api/v1")
router.include_router(user_profile_router, prefix="/api/v1")
router.include_router(users_router, prefix="/api/v1")
