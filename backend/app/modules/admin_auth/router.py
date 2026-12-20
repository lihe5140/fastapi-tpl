from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request

from app.core.rate_limit import clear_login_rate_limit, enforce_login_rate_limit
from app.core.security import hash_password, verify_password
from app.core.time import utcnow
from app.database.dependencies import DBSession
from app.modules.admin_auth.dependencies import CurrentAdmin
from app.modules.admin_auth.models import AdminAccount
from app.modules.admin_auth.schemas import (
    AdminLoginRequest,
    AdminResponse,
    PasswordChange,
    RefreshRequest,
    TokenResponse,
)
from app.modules.admin_auth.service import (
    admin_login,
    revoke_admin_sessions,
    revoke_refresh_token,
    rotate_refresh_token,
)
from app.modules.admin_policy.dependencies import require_admin_permission
from app.modules.system_log.service import add_operation_log

router = APIRouter(prefix="/admin/auth", tags=["管理员认证"])


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="管理员登录",
    description=("校验管理员账号和密码，验证通过后返回访问令牌及刷新令牌。"),
)
async def login(
    body: AdminLoginRequest,
    request: Request,
    session: DBSession,
) -> TokenResponse:
    await enforce_login_rate_limit(request, f"admin:{body.username}")
    tokens = await admin_login(session, request, body.username, body.password)
    await clear_login_rate_limit(request, f"admin:{body.username}")
    return TokenResponse(**tokens)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="刷新管理员令牌",
    description=("使用有效的刷新令牌轮换签发管理员访问令牌和新的刷新令牌。"),
)
async def refresh(
    body: RefreshRequest,
    request: Request,
    session: DBSession,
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
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.auth.logout", "身份认证"))
    ],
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
    request: Request,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("system.auth.me", "身份认证"))],
) -> AdminResponse:
    result = AdminResponse.model_validate(admin)
    state = request.app.state
    result.permissions = [
        code
        for code, r in state.permission_resources.items()
        if (state.settings.developer_tools or not code.startswith("system.policy."))
        and state.policy_manager.enforce(str(admin.id), r.path, r.method)
    ]
    return result


@router.post("/password", status_code=204, summary="修改本人密码并撤销已有会话")
async def change_password(
    body: PasswordChange,
    request: Request,
    admin: CurrentAdmin,
    session: DBSession,
) -> None:
    await enforce_login_rate_limit(request, f"admin-password:{admin.id}")
    await session.refresh(admin, with_for_update=True)
    if not verify_password(body.current_password, admin.password_hash):
        raise HTTPException(status_code=400, detail="当前密码错误")
    if body.current_password == body.new_password:
        raise HTTPException(status_code=400, detail="新密码须与当前密码不同")
    admin.password_hash = hash_password(body.new_password)
    admin.password_changed_at = utcnow()
    admin.must_change_password = False
    await revoke_admin_sessions(session, admin)
    add_operation_log(
        session,
        request,
        admin,
        module="admin_auth",
        operation="change_password",
        description="修改本人密码",
        response_status=204,
    )
    await session.commit()
