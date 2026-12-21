from fastapi import APIRouter, Request

from app.database.dependencies import DBSession
from app.modules.shared.config.public import read_public_settings
from app.modules.shared.config.registry import Basic

router = APIRouter(tags=["系统配置"])


@router.get("/settings", summary="获取登录页及后台公开品牌参数")
async def public_settings(request: Request, session: DBSession) -> Basic:
    return await read_public_settings(request, session)
