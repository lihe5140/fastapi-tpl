from fastapi import APIRouter

from app.api.tags import ApiTag
from app.modules.app.auth.router import profile_router as user_profile_router
from app.modules.app.auth.router import router as user_auth_router

router = APIRouter()
router.include_router(user_auth_router, tags=[ApiTag.USER_AUTH])
router.include_router(user_profile_router, tags=[ApiTag.USER_PROFILE])
