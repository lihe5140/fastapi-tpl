from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import NaiveDatetime
from sqlalchemy import func, select

from app.core.time import china_now
from app.database.dependencies import DBSession
from app.modules.admin.system.account.models import AdminAccount
from app.modules.admin.system.policy.dependencies import require_admin_permission
from app.modules.admin.user.account import schemas as schema
from app.modules.admin.user.account import service
from app.modules.admin.user.account.models import UserManagement
from app.modules.shared.config.registry import USER
from app.modules.shared.config.service import runtime_values
from app.modules.shared.log.models import LoginLog
from app.modules.shared.user.account import avatar
from app.modules.shared.user.account.masking import mask
from app.modules.shared.user.account.models import UserAuthIdentity, UserProfile
from app.modules.shared.user.account.service import (
    change_password,
    create_user,
    revoke_user_sessions,
)

router = APIRouter(prefix="/users", tags=["客户端用户"])
PageNumber = Annotated[int, Query(ge=1, description="页码")]
Size = Annotated[int, Query(ge=1, le=100, description="每页条数")]


@router.get("", summary="分页查询客户端用户", response_model_exclude_unset=True)
async def users(
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("user.account.list", "客户端用户"))
    ],
    page: PageNumber = 1,
    page_size: Size = 20,
    user_id: int | None = Query(None, ge=1, description="用户 ID"),
    keyword: str | None = Query(None, max_length=128, description="昵称关键词、完整手机号或邮箱"),
    identity_type: Literal["email", "mobile"] | None = None,
    status: Literal["active", "disabled"] | None = None,
    registered_start: NaiveDatetime | None = None,
    registered_end: NaiveDatetime | None = None,
    login_start: NaiveDatetime | None = None,
    login_end: NaiveDatetime | None = None,
) -> schema.UserPage:
    config = await runtime_values(request, session, USER)
    return await service.search(
        session,
        page,
        page_size,
        user_id,
        keyword,
        identity_type,
        status,
        registered_start,
        registered_end,
        login_start,
        login_end,
        request,
        admin,
        config["admin_creation_enabled"],
    )


@router.get("/{user_id}", summary="查看客户端用户资料")
async def detail(
    user_id: int,
    session: DBSession,
    _admin: Annotated[
        AdminAccount, Depends(require_admin_permission("user.account.detail", "客户端用户"))
    ],
) -> schema.Detail:
    user = await service.account(session, user_id)
    profile = await session.scalar(select(UserProfile).where(UserProfile.user_id == user_id))
    kinds = await session.scalars(
        select(UserAuthIdentity.identity_type).where(UserAuthIdentity.user_id == user_id)
    )
    return schema.Detail(
        **service.summary(user, profile, list(kinds)).model_dump(),
        birthday=profile.birthday.isoformat() if profile and profile.birthday else None,
        signature=profile.signature if profile else None,
        must_change_password=user.must_change_password,
        password_changed_at=user.password_changed_at,
    )


@router.get("/{user_id}/avatar/{code}", summary="读取客户端用户头像")
async def photo(
    user_id: int,
    code: str,
    request: Request,
    session: DBSession,
    _admin: Annotated[
        AdminAccount, Depends(require_admin_permission("user.account.avatar", "客户端用户"))
    ],
) -> Response:
    await service.account(session, user_id)
    return await avatar.read_avatar(session, request, user_id, code)


@router.get("/{user_id}/contacts", summary="查看完整联系方式")
async def contacts(
    user_id: int,
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("user.account.view_sensitive", "客户端用户"))
    ],
) -> schema.Contacts:
    user = await service.account(session, user_id)
    result = schema.Contacts(email=user.email, mobile=user.mobile)
    await service.audit(
        session, request, admin, user_id, "contacts", "查看客户端用户完整联系方式", 200
    )
    return result


@router.get("/{user_id}/identities", summary="查看客户端登录身份")
async def identities(
    user_id: int,
    session: DBSession,
    _admin: Annotated[
        AdminAccount, Depends(require_admin_permission("user.account.identities", "客户端用户"))
    ],
) -> list[schema.Identity]:
    await service.account(session, user_id)
    rows = await session.scalars(
        select(UserAuthIdentity).where(UserAuthIdentity.user_id == user_id)
    )
    return [
        schema.Identity(
            identity_type=i.identity_type,
            identifier=mask(i.identifier),
            provider=i.provider,
            created_at=i.created_at,
        )
        for i in rows
    ]


@router.get("/{user_id}/login-logs", summary="查看客户端登录记录")
async def logs(
    user_id: int,
    session: DBSession,
    _admin: Annotated[
        AdminAccount, Depends(require_admin_permission("user.account.logs", "客户端用户"))
    ],
    page: PageNumber = 1,
    page_size: Size = 20,
) -> schema.Page[schema.Login]:
    await service.account(session, user_id)
    filters = (LoginLog.account_type == "user", LoginLog.account_id == user_id)
    total = await session.scalar(select(func.count(LoginLog.id)).where(*filters))
    rows = await session.scalars(
        select(LoginLog)
        .where(*filters)
        .order_by(LoginLog.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return schema.Page(
        items=[schema.Login.model_validate(row) for row in rows],
        total=total or 0,
        page=page,
        page_size=page_size,
    )


@router.post("", status_code=201, summary="新增客户端用户")
async def create(
    body: schema.Create,
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("user.account.create", "客户端用户"))
    ],
) -> schema.Created:
    config = await runtime_values(request, session, USER)
    if not config["admin_creation_enabled"]:
        raise HTTPException(403, "系统配置已关闭后台新增客户端用户")
    user = await create_user(
        session, body.identity_type, body.identifier, body.password, temporary=True
    )
    await service.audit(session, request, admin, user.id, "create", "新增客户端用户", 201)
    return schema.Created(id=user.id)


@router.get("/{user_id}/management", summary="查看客户端用户管理信息")
async def management(
    user_id: int,
    session: DBSession,
    _admin: Annotated[
        AdminAccount, Depends(require_admin_permission("user.account.management", "客户端用户"))
    ],
) -> schema.Management:
    await service.account(session, user_id)
    info = await session.get(UserManagement, user_id)
    return schema.Management.model_validate(info) if info else schema.Management()


@router.patch("/{user_id}/remark", status_code=204, summary="修改客户端用户管理备注")
async def remark(
    user_id: int,
    body: schema.Remark,
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("user.account.remark", "客户端用户"))
    ],
) -> None:
    await service.account(session, user_id, lock=True)
    info = await service.management_for_update(session, user_id, admin.id)
    info.remark = body.remark or None
    await service.audit(session, request, admin, user_id, "remark", "修改客户端用户管理备注")


@router.patch("/{user_id}/status", status_code=204, summary="设置客户端用户状态")
async def status(
    user_id: int,
    body: schema.Status,
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("user.account.status", "客户端用户"))
    ],
) -> None:
    user = await service.account(session, user_id, lock=True)
    if user.status == body.status:
        raise HTTPException(409, "用户状态已变化，请刷新列表")
    info = await service.management_for_update(session, user_id, admin.id)
    user.status = body.status
    info.disabled_reason = body.reason
    info.disabled_at = china_now() if body.status == "disabled" else None
    info.disabled_by = admin.id if body.status == "disabled" else None
    if body.status == "disabled":
        await revoke_user_sessions(session, user)
    await service.audit(
        session,
        request,
        admin,
        user_id,
        "status",
        "停用客户端用户" if body.status == "disabled" else "启用客户端用户",
    )


@router.post("/{user_id}/reset-password", status_code=204, summary="重置客户端用户密码")
async def reset(
    user_id: int,
    body: schema.Reset,
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("user.account.reset", "客户端用户"))
    ],
) -> None:
    user = await service.account(session, user_id, lock=True)
    await change_password(session, user, body.password)
    await service.audit(session, request, admin, user_id, "reset", "重置客户端用户密码")


@router.delete("/{user_id}/sessions", status_code=204, summary="撤销客户端全部会话")
async def revoke(
    user_id: int,
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("user.account.revoke", "客户端用户"))
    ],
) -> None:
    user = await service.account(session, user_id, lock=True)
    await revoke_user_sessions(session, user)
    await service.audit(session, request, admin, user_id, "revoke", "撤销客户端全部会话")
