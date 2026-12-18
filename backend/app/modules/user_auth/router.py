from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.rate_limit import clear_login_rate_limit, enforce_login_rate_limit
from app.database.dependencies import get_db
from app.modules.admin_auth.schemas import RefreshRequest, TokenResponse
from app.modules.admin_auth.service import (
    register_user,
    revoke_refresh_token,
    rotate_refresh_token,
    user_login,
)
from app.modules.user_auth.dependencies import get_current_user
from app.modules.user_auth.models import UserAccount, UserProfile
from app.modules.user_auth.schemas import (
    UserLoginRequest,
    UserProfileResponse,
    UserProfileUpdate,
    UserRegisterRequest,
    UserResponse,
)

router = APIRouter(prefix="/app/auth", tags=["user-auth"])
profile_router = APIRouter(prefix="/app/profile", tags=["user-profile"])


@router.post("/register", response_model=TokenResponse)
async def register(
    body: UserRegisterRequest,
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> TokenResponse:
    if not request.app.state.settings.user_registration_enabled:
        raise HTTPException(status_code=403, detail="User registration is disabled")
    await enforce_login_rate_limit(request, f"register:{body.identifier}")
    tokens = await register_user(
        session,
        request,
        identity_type=body.identity_type,
        identifier=body.identifier,
        password=body.password,
    )
    await clear_login_rate_limit(request, f"register:{body.identifier}")
    return TokenResponse(**tokens)


@router.post("/login", response_model=TokenResponse)
async def login(
    body: UserLoginRequest,
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> TokenResponse:
    await enforce_login_rate_limit(request, f"user:{body.identifier}")
    tokens = await user_login(session, request, body.identifier, body.password)
    await clear_login_rate_limit(request, f"user:{body.identifier}")
    return TokenResponse(**tokens)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    body: RefreshRequest,
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> TokenResponse:
    tokens = await rotate_refresh_token(session, request, body.refresh_token, "user")
    return TokenResponse(**tokens)


@router.post("/logout", status_code=204)
async def logout(
    request: Request,
    body: RefreshRequest,
    session: AsyncSession = Depends(get_db),
    user: UserAccount = Depends(get_current_user),
) -> None:
    await revoke_refresh_token(
        session,
        request,
        body.refresh_token,
        "user",
        user.id,
        user.email or user.mobile or str(user.id),
    )


@router.get("/me", response_model=UserResponse)
async def me(user: UserAccount = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(user)


@profile_router.get("", response_model=UserProfileResponse)
async def get_profile(
    user: UserAccount = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> UserProfileResponse:
    profile = await session.scalar(select(UserProfile).where(UserProfile.user_id == user.id))
    if profile is None:
        return UserProfileResponse(user_id=user.id)
    return UserProfileResponse.model_validate(profile)


@profile_router.patch("", response_model=UserProfileResponse)
async def update_profile(
    body: UserProfileUpdate,
    user: UserAccount = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> UserProfileResponse:
    profile = await session.scalar(
        select(UserProfile).where(UserProfile.user_id == user.id).with_for_update()
    )
    if profile is None:
        profile = UserProfile(user_id=user.id)
        session.add(profile)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    await session.commit()
    await session.refresh(profile)
    return UserProfileResponse.model_validate(profile)
