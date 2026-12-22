from contextlib import AbstractAsyncContextManager, nullcontext
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, UploadFile
from sqlalchemy import select
from starlette.concurrency import run_in_threadpool

from app.core.rate_limit import clear_login_rate_limit
from app.core.security import hash_password, verify_password
from app.core.time import china_now
from app.database.dependencies import DBSession
from app.modules.admin.system.account.models import AdminAccount
from app.modules.admin.system.auth.dependencies import CurrentAdmin
from app.modules.admin.system.auth.profile import (
    AVATAR_PREFIX,
    MAX_BYTES,
    editable_profile,
    get_profile,
    profile_response,
)
from app.modules.admin.system.auth.schemas import (
    AdminLoginRequest,
    AdminResponse,
    AvatarResponse,
    PasswordChange,
    ProfileResponse,
    ProfileUpdate,
)
from app.modules.admin.system.auth.service import (
    admin_login,
    revoke_admin_sessions,
)
from app.modules.admin.system.auth.session import POLICY
from app.modules.admin.system.log.service import log_change
from app.modules.admin.system.policy.dependencies import require_admin_permission
from app.modules.shared.config.dependencies import enforce_login_rate_limit
from app.modules.shared.files import service as files
from app.modules.shared.files.models import FileReference, StoredFile
from app.modules.shared.files.validation import MB, image_bytes
from app.modules.shared.log.sanitizer import pick
from app.modules.shared.session.schemas import RefreshRequest, TokenResponse
from app.modules.shared.session.service import revoke_refresh_token, rotate_refresh_token

router = APIRouter(prefix="/auth")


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
    tokens = await rotate_refresh_token(session, request, body.refresh_token, POLICY)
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
        session, request, body.refresh_token, POLICY, admin.id, admin.username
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


@router.post(
    "/password",
    status_code=204,
    summary="修改本人密码并撤销已有会话",
    description=(
        "验证当前密码后设置新密码，解除强制改密要求并撤销所有管理员会话。成功后需重新登录。"
    ),
)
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
    await log_change(
        session,
        request,
        admin,
        module="admin_auth",
        business_id=admin.id,
        operation="change_password",
        description="修改本人密码",
        response_status=204,
    )
    await session.commit()


@router.get(
    "/profile",
    summary="查看本人资料",
    description="返回当前管理员的账号、角色、所属部门路径、联系方式及头像等个人资料。",
)
async def read_profile(admin: CurrentAdmin, session: DBSession) -> ProfileResponse:
    return await profile_response(session, admin, await get_profile(session, admin.id))


@router.patch(
    "/profile",
    summary="更新本人资料",
    description=(
        "按提交字段更新姓名、邮箱、手机号、岗位或个人简介。"
        "账号、角色和部门由管理员账号管理接口维护。"
    ),
)
async def update_profile(
    body: ProfileUpdate, request: Request, admin: CurrentAdmin, session: DBSession
) -> ProfileResponse:
    changes = body.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(422, "请提供要修改的字段")
    profile = await editable_profile(session, admin)
    fields = {"email", "mobile"}
    before = pick(admin, fields)
    for key, value in changes.items():
        setattr(admin if key in {"email", "mobile"} else profile, key, value)
    await log_change(
        session,
        request,
        admin,
        module="admin_auth",
        business_id=admin.id,
        operation="update_profile",
        body=pick(changes, fields),
        before=before,
        after=pick(admin, fields),
        description="更新本人资料",
        params={"fields": sorted(changes)},
    )
    result = await profile_response(session, admin, profile)
    await session.commit()
    return result


@router.get(
    "/avatar/{filename}",
    summary="读取本人头像",
    description="按文件名读取当前管理员正在使用的 WebP 头像。文件名与本人当前头像不符时返回 404。",
)
async def read_avatar(
    filename: str, request: Request, admin: CurrentAdmin, session: DBSession
) -> Response:
    profile = await get_profile(session, admin.id)
    if not profile or profile.avatar != AVATAR_PREFIX + filename or not filename.endswith(".webp"):
        raise HTTPException(404, "头像不存在")
    row = await session.scalar(
        select(StoredFile).where(
            *files.owned(admin.id, owner_type="admin"),
            StoredFile.category == "avatar",
            StoredFile.file_code == filename[:-5],
        )
    )
    if row:
        return Response(
            await files.read(request.app.state.settings, row),
            media_type="image/webp",
            headers={"Cache-Control": "private, no-store"},
        )
    path = request.app.state.settings.avatar_dir / filename
    try:
        data = await run_in_threadpool(path.read_bytes)
    except FileNotFoundError as exc:
        raise HTTPException(404, "头像不存在") from exc
    return Response(data, media_type="image/webp", headers={"Cache-Control": "private, no-store"})


async def change_avatar(
    request: Request, admin: AdminAccount, session: DBSession, data: bytes | None
) -> AvatarResponse:
    context: AbstractAsyncContextManager[StoredFile | None] = nullcontext()
    if data is not None:
        config = await files.allow(request, session, admin.id, owner_type="admin")
        if (
            len(data)
            > min(config.file_max_size_mb, config.image_max_size_mb, config.avatar_max_size_mb) * MB
        ):
            raise HTTPException(413, "头像超过上传限制")
        converted = await run_in_threadpool(image_bytes, data, config.formats, avatar=True)
        context = files.store(
            session,
            request.app.state.settings,
            config.storage_default,
            admin.id,
            "头像.webp",
            converted,
            "webp",
            "image/webp",
            "avatar",
            owner_type="admin",
        )
    async with context as entry:
        profile = await editable_profile(session, admin)
        old = profile.avatar
        if old:
            previous = await session.scalar(
                select(StoredFile)
                .where(
                    *files.owned(admin.id, owner_type="admin"),
                    StoredFile.category == "avatar",
                    StoredFile.file_code == old.rsplit("/", 1)[-1][:-5],
                )
                .with_for_update()
            )
            if previous:
                ref = await session.scalar(
                    select(FileReference)
                    .where(
                        FileReference.file_id == previous.id,
                        FileReference.business_type == "admin_profile",
                        FileReference.business_id == admin.id,
                        FileReference.field_name == "avatar",
                    )
                    .with_for_update()
                )
                if ref:
                    await session.delete(ref)
                    await session.flush()
                    if not await files.referenced(session, previous):
                        previous.status = "deleted"
                        previous.deleted_at = china_now()
        new = None
        if entry:
            session.add(
                FileReference(
                    file_id=entry.id,
                    business_type="admin_profile",
                    business_id=admin.id,
                    field_name="avatar",
                )
            )
            new = AVATAR_PREFIX + entry.file_code + ".webp"
        profile.avatar = new
        await log_change(
            session,
            request,
            admin,
            module="admin_auth",
            business_id=admin.id,
            operation="upload_avatar" if new else "reset_avatar",
            before={"has_avatar": bool(old)},
            after={"has_avatar": bool(new)},
            description="更换本人头像" if new else "恢复默认头像",
        )
        await session.commit()
    return AvatarResponse(avatar=new)


@router.post(
    "/avatar",
    summary="上传本人头像",
    description=(
        "通过 file 字段上传头像，校验图片格式和大小后转换为 WebP，替换当前头像并返回新地址。"
    ),
)
async def upload_avatar(
    file: UploadFile, request: Request, admin: CurrentAdmin, session: DBSession
) -> AvatarResponse:
    return await change_avatar(request, admin, session, await file.read(MAX_BYTES + 1))


@router.delete(
    "/avatar",
    summary="恢复默认头像",
    description="解除当前管理员的自定义头像关联，返回空头像地址，供客户端显示默认头像。",
)
async def reset_avatar(request: Request, admin: CurrentAdmin, session: DBSession) -> AvatarResponse:
    return await change_avatar(request, admin, session, None)
