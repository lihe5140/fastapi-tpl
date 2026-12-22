from fastapi import APIRouter, HTTPException, Request, Response, UploadFile
from sqlalchemy import select

from app.core.rate_limit import clear_login_rate_limit
from app.database.dependencies import DBSession
from app.modules.app.auth.dependencies import AuthenticatedUser, CurrentUser
from app.modules.app.auth.schemas import (
    PasswordChange,
    UserLoginRequest,
    UserProfileResponse,
    UserResponse,
    UserTokenResponse,
)
from app.modules.app.auth.service import (
    register_user,
    rename_user,
    user_login,
)
from app.modules.app.auth.session import POLICY
from app.modules.shared.config.dependencies import enforce_login_rate_limit
from app.modules.shared.config.registry import USER
from app.modules.shared.config.service import runtime_values
from app.modules.shared.session.schemas import RefreshRequest
from app.modules.shared.session.service import revoke_refresh_token, rotate_refresh_token
from app.modules.shared.user.account import avatar
from app.modules.shared.user.account.models import UserAccount, UserProfile
from app.modules.shared.user.account.schemas import UserProfileUpdate, UserRegisterRequest
from app.modules.shared.user.account.service import change_password

router = APIRouter(prefix="/auth")
profile_router = APIRouter(prefix="/profile")


@router.post(
    "/register",
    response_model=UserTokenResponse,
    summary="用户注册",
    description=("创建用户账号并签发访问令牌和刷新令牌；注册功能关闭时返回 403。"),
)
async def register(
    body: UserRegisterRequest,
    request: Request,
    session: DBSession,
) -> UserTokenResponse:
    config = await runtime_values(request, session, USER)
    if not config["registration_enabled"]:
        raise HTTPException(status_code=403, detail="User registration is disabled")
    await enforce_login_rate_limit(request, f"register:{body.identifier}", session)
    tokens = await register_user(
        session,
        request,
        identity_type=body.identity_type,
        identifier=body.identifier,
        password=body.password,
    )
    await clear_login_rate_limit(request, f"register:{body.identifier}")
    return UserTokenResponse(**tokens)


@router.post(
    "/login",
    response_model=UserTokenResponse,
    summary="用户登录",
    description=("使用邮箱或手机号及密码验证身份，成功后返回访问令牌和刷新令牌。"),
)
async def login(
    body: UserLoginRequest,
    request: Request,
    session: DBSession,
) -> UserTokenResponse:
    await enforce_login_rate_limit(request, f"user:{body.identifier}", session)
    tokens = await user_login(session, request, body.identifier, body.password)
    await clear_login_rate_limit(request, f"user:{body.identifier}")
    return UserTokenResponse(**tokens)


@router.post(
    "/refresh",
    response_model=UserTokenResponse,
    summary="刷新用户令牌",
    description="使用有效的刷新令牌轮换签发用户访问令牌和新的刷新令牌。",
)
async def refresh(
    body: RefreshRequest,
    request: Request,
    session: DBSession,
) -> UserTokenResponse:
    tokens = await rotate_refresh_token(session, request, body.refresh_token, POLICY)
    return UserTokenResponse(**tokens)


@router.post(
    "/logout",
    status_code=204,
    summary="用户退出登录",
    description="撤销本次会话的刷新令牌；此接口需要用户访问令牌。",
)
async def logout(
    request: Request,
    body: RefreshRequest,
    session: DBSession,
    user: AuthenticatedUser,
) -> None:
    await revoke_refresh_token(
        session,
        request,
        body.refresh_token,
        POLICY,
        user.id,
        user.email or user.mobile or str(user.id),
    )


@router.post(
    "/password",
    status_code=204,
    summary="修改本人密码并撤销全部会话",
    description=(
        "校验当前密码后更新本地登录密码并撤销全部客户端会话。当前密码错误或新旧密码相同时返回 400。"
    ),
)
async def password(
    body: PasswordChange, user: AuthenticatedUser, session: DBSession, request: Request
) -> None:
    key = f"password:{user.id}"
    await enforce_login_rate_limit(request, key, session)
    await change_password(session, user, body.new_password, body.current_password)
    await session.commit()
    await clear_login_rate_limit(request, key)


@router.get(
    "/me",
    response_model=UserResponse,
    summary="获取当前用户信息",
    description="根据当前访问令牌返回已登录用户的基本信息。",
)
async def me(user: AuthenticatedUser) -> UserResponse:
    return UserResponse.model_validate(user)


def profile_response(user: UserAccount, profile: UserProfile | None) -> UserProfileResponse:
    return UserProfileResponse(
        user_id=user.id,
        username=user.username,
        can_change_username=user.username_changed_at is None,
        nickname=profile.nickname if profile else None,
        avatar=profile.avatar if profile else None,
        gender=profile.gender if profile else None,
        birthday=profile.birthday if profile else None,
        signature=profile.signature if profile else None,
    )


@profile_router.get(
    "",
    response_model=UserProfileResponse,
    summary="查询个人资料",
    description="返回本人用户名、剩余改名资格和个人资料。未填写的资料字段返回空值。",
)
async def get_profile(
    user: CurrentUser,
    session: DBSession,
) -> UserProfileResponse:
    profile = await session.scalar(select(UserProfile).where(UserProfile.user_id == user.id))
    return profile_response(user, profile)


@profile_router.patch(
    "",
    response_model=UserProfileResponse,
    summary="更新个人资料",
    description=(
        "仅更新提交的字段。用户名仅能成功修改一次，重名或次数用尽返回 409，提交原名不消耗次数。"
    ),
)
async def update_profile(
    body: UserProfileUpdate,
    user: CurrentUser,
    session: DBSession,
) -> UserProfileResponse:
    if body.username is not None:
        await rename_user(session, user, body.username)
    profile = await avatar.profile_for_update(session, user.id)
    for field, value in body.model_dump(exclude_unset=True, exclude={"username"}).items():
        setattr(profile, field, value)
    await session.commit()
    await session.refresh(profile)
    return profile_response(user, profile)


@profile_router.get(
    "/avatar/{code}",
    summary="读取本人头像",
    description="根据头像标识读取当前登录用户的头像图片，仅允许访问本人当前关联的头像。",
)
async def read_avatar(
    code: str, user: CurrentUser, session: DBSession, request: Request
) -> Response:
    return await avatar.read_avatar(session, request, user.id, code)


async def save_avatar(
    session: DBSession, request: Request, user: CurrentUser, data: bytes | None
) -> UserProfileResponse:
    profile = await avatar.profile_for_update(session, user.id)
    async with avatar.replace_avatar(session, request, profile, data):
        await session.commit()
    return profile_response(user, profile)


@profile_router.post(
    "/avatar",
    summary="更新本人头像",
    description=(
        "通过 file 字段上传图片，校验并处理后替换当前客户端用户的头像，返回更新后的个人资料。"
    ),
)
async def upload_avatar(
    file: UploadFile, user: CurrentUser, session: DBSession, request: Request
) -> UserProfileResponse:
    return await save_avatar(session, request, user, await file.read(avatar.MAX_BYTES + 1))


@profile_router.delete(
    "/avatar",
    summary="恢复默认头像",
    description="清除当前登录用户的自定义头像关联，恢复默认头像，保留其他个人资料。",
)
async def reset_avatar(
    user: CurrentUser, session: DBSession, request: Request
) -> UserProfileResponse:
    return await save_avatar(session, request, user, None)
