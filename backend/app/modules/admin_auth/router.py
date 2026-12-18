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

router = APIRouter(prefix="/admin/auth", tags=["admin-auth"])


@router.post("/login", response_model=TokenResponse)
async def login(
    body: AdminLoginRequest,
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> TokenResponse:
    await enforce_login_rate_limit(request, f"admin:{body.username}")
    tokens = await admin_login(session, request, body.username, body.password)
    await clear_login_rate_limit(request, f"admin:{body.username}")
    return TokenResponse(**tokens)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    body: RefreshRequest,
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> TokenResponse:
    tokens = await rotate_refresh_token(session, request, body.refresh_token, "admin")
    return TokenResponse(**tokens)


@router.post("/logout", status_code=204)
async def logout(
    request: Request,
    body: RefreshRequest,
    session: AsyncSession = Depends(get_db),
    admin: AdminAccount = Depends(require_admin_permission()),
) -> None:
    await revoke_refresh_token(
        session, request, body.refresh_token, "admin", admin.id, admin.username
    )


@router.get("/me", response_model=AdminResponse)
async def me(
    admin: AdminAccount = Depends(require_admin_permission()),
) -> AdminResponse:
    return AdminResponse.model_validate(admin)
