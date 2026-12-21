from fastapi import APIRouter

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
router.include_router(settings_router)
router.include_router(dictionary_router)
router.include_router(asset_router)
router.include_router(files_router)
router.include_router(mail_router)
router.include_router(admin_auth_router)
router.include_router(department_router)
router.include_router(admin_account_router)
router.include_router(admin_menu_router)
router.include_router(role_router)
router.include_router(admin_policy_router)
router.include_router(system_log_router)
router.include_router(users_router)
