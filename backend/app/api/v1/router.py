from fastapi import APIRouter

from app.api.tags import ApiTag
from app.api.v1 import admin, health, public
from app.api.v1.app import router as app_router

router = APIRouter()
router.include_router(health.router, tags=[ApiTag.HEALTH])
router.include_router(public.router, prefix="/api/v1/public", tags=[ApiTag.SYSTEM_CONFIG])
router.include_router(admin.router, prefix="/api/v1/admin")
router.include_router(app_router, prefix="/api/v1/app")
