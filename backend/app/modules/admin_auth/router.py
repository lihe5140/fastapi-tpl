from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.rate_limit import clear_login_rate_limit, enforce_login_rate_limit
from app.database.dependencies import get_db
from app.modules.admin_auth.dependencies import get_current_admin
from app.modules.admin_auth.models import AdminAccount
from app.modules.admin_auth.schemas import (
    AdminLoginRequest,
    AdminResponse,
    RefreshRequest,
    TokenResponse,
)
from app.modules.admin_auth.service import (
    admin_login,
    revoke_refresh_token,
    rotate_refresh_token,
)
from app.modules.admin_policy.dependencies import require_admin_permission

router = APIRouter(prefix="/admin/auth", tags=["管理员认证"])


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="管理员登录",
    description=(
        "校验管理员账号和密码，验证通过后返回访问令牌及刷新令牌。"
    ),
)
async def login(
    body: AdminLoginRequest,
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> TokenResponse:
    await enforce_login_rate_limit(request, f"admin:{body.username}")
    tokens = await admin_login(session, request, body.username, body.password)
    await clear_login_rate_limit(request, f"admin:{body.username}")
    return TokenResponse(**tokens)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="刷新管理员令牌",
    description=(
        "使用有效的刷新令牌轮换签发管理员访问令牌和新的刷新令牌。"
    ),
)
async def refresh(
    body: RefreshRequest,
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> TokenResponse:
    tokens = await rotate_refresh_token(session, request, body.refresh_token, "admin")
    return TokenResponse(**tokens)


@router.post(
    "/logout",
    status_code=204,
    summary="管理员退出登录",
    description="撤销本次会话的刷新令牌；此接口需要管理员访问令牌。",
)
async def logout(
    request: Request,
    body: RefreshRequest,
    session: AsyncSession = Depends(get_db),
    admin: AdminAccount = Depends(require_admin_permission()),
) -> None:
    await revoke_refresh_token(
        session, request, body.refresh_token, "admin", admin.id, admin.username
    )


@router.get(
    "/me",
    response_model=AdminResponse,
    summary="获取当前管理员信息",
    description="根据当前访问令牌返回已登录管理员的基本信息。",
)
async def me(
    admin: AdminAccount = Depends(require_admin_permission()),
) -> AdminResponse:
    return AdminResponse.model_validate(admin)
