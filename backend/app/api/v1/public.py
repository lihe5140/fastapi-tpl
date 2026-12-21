from fastapi import APIRouter, Request

from app.database.dependencies import DBSession
from app.modules.shared.config.public import read_public_settings
from app.modules.shared.config.registry import Basic

router = APIRouter(tags=["系统配置"])


@router.get(
    "/settings",
    summary="获取登录页及后台公开品牌参数",
    description="无需登录即可读取系统名称、登录页文案、页脚及备案信息，仅返回允许公开的品牌字段。",
)
async def public_settings(request: Request, session: DBSession) -> Basic:
    return await read_public_settings(request, session)
