from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, UploadFile
from starlette.concurrency import run_in_threadpool

from app.core.rate_limit import clear_login_rate_limit, enforce_login_rate_limit
from app.core.security import hash_password, verify_password
from app.core.time import china_now
from app.database.dependencies import DBSession
from app.modules.admin_auth.dependencies import CurrentAdmin
from app.modules.admin_auth.models import AdminAccount
from app.modules.admin_auth.profile import (
    AVATAR_PREFIX,
    MAX_BYTES,
    editable_profile,
    get_profile,
    profile_response,
    remove_avatar,
    store_avatar,
)
from app.modules.admin_auth.schemas import (
    AdminLoginRequest,
    AdminResponse,
    AvatarResponse,
    PasswordChange,
    ProfileResponse,
    ProfileUpdate,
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
    limits = await enforce_login_rate_limit(request, f"admin:{body.username}", session)
    tokens = await admin_login(session, request, body.username, body.password, limits)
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
    session: DBSession,
    request: Request,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("system.auth.me", "身份认证"))],
) -> AdminResponse:
    result = AdminResponse.model_validate(admin)
    profile = await get_profile(session, admin.id)
    if profile:
        result.real_name = profile.real_name
        result.avatar = profile.avatar
    state = request.app.state
    result.permissions = [
        code
        for code, r in state.permission_resources.items()
        if state.policy_manager.enforce(str(admin.id), r.path, r.method)
    ]
    return result


@router.post("/password", status_code=204, summary="修改本人密码并撤销已有会话")
async def change_password(
    body: PasswordChange,
    request: Request,
    admin: CurrentAdmin,
    session: DBSession,
) -> None:
    await enforce_login_rate_limit(request, f"admin-password:{admin.id}", session)
    await session.refresh(admin, with_for_update=True)
    if not verify_password(body.current_password, admin.password_hash):
        raise HTTPException(status_code=400, detail="当前密码错误")
    if body.current_password == body.new_password:
        raise HTTPException(status_code=400, detail="新密码须与当前密码不同")
    admin.password_hash = hash_password(body.new_password)
    admin.password_changed_at = china_now()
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


@router.get("/profile", summary="查看本人资料")
async def read_profile(admin: CurrentAdmin, session: DBSession) -> ProfileResponse:
    return await profile_response(session, admin, await get_profile(session, admin.id))


@router.patch("/profile", summary="更新本人资料")
async def update_profile(
    body: ProfileUpdate, request: Request, admin: CurrentAdmin, session: DBSession
) -> ProfileResponse:
    changes = body.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(422, "请提供要修改的字段")
    profile = await editable_profile(session, admin)
    for key, value in changes.items():
        setattr(admin if key in {"email", "mobile"} else profile, key, value)
    add_operation_log(
        session,
        request,
        admin,
        module="admin_auth",
        operation="update_profile",
        description="更新本人资料",
        params={"fields": sorted(changes)},
    )
    result = await profile_response(session, admin, profile)
    await session.commit()
    return result


@router.get("/avatar/{filename}", summary="读取本人头像")
async def read_avatar(
    filename: str, request: Request, admin: CurrentAdmin, session: DBSession
) -> Response:
    profile = await get_profile(session, admin.id)
    if not profile or profile.avatar != AVATAR_PREFIX + filename or not filename.endswith(".webp"):
        raise HTTPException(404, "头像不存在")
    path = request.app.state.settings.avatar_dir / filename
    try:
        data = await run_in_threadpool(path.read_bytes)
    except FileNotFoundError as exc:
        raise HTTPException(404, "头像不存在") from exc
    return Response(data, media_type="image/webp", headers={"Cache-Control": "private, no-store"})


async def change_avatar(
    request: Request, admin: AdminAccount, session: DBSession, data: bytes | None
) -> AvatarResponse:
    directory = request.app.state.settings.avatar_dir
    new = await run_in_threadpool(store_avatar, directory, data) if data is not None else None
    try:
        profile = await editable_profile(session, admin)
        old = profile.avatar
        profile.avatar = new
        add_operation_log(
            session,
            request,
            admin,
            module="admin_auth",
            operation="upload_avatar" if new else "reset_avatar",
            description="更换本人头像" if new else "恢复默认头像",
        )
        await session.commit()
    except Exception:
        await run_in_threadpool(remove_avatar, directory, new)
        raise
    await run_in_threadpool(remove_avatar, directory, old)
    return AvatarResponse(avatar=new)


@router.post("/avatar", summary="上传本人头像")
async def upload_avatar(
    file: UploadFile, request: Request, admin: CurrentAdmin, session: DBSession
) -> AvatarResponse:
    return await change_avatar(request, admin, session, await file.read(MAX_BYTES + 1))


@router.delete("/avatar", summary="恢复默认头像")
async def reset_avatar(request: Request, admin: CurrentAdmin, session: DBSession) -> AvatarResponse:
    return await change_avatar(request, admin, session, None)
