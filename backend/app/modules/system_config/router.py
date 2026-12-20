from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, select

from app.database.dependencies import DBSession
from app.modules.admin_auth.models import AdminAccount
from app.modules.admin_policy.dependencies import require_admin_permission
from app.modules.system_config import service
from app.modules.system_config.models import ConfigHistory
from app.modules.system_config.registry import BASIC, GROUPS, Basic, Group
from app.modules.system_config.schemas import (
    GroupDetail,
    GroupInfo,
    HistoryItem,
    HistoryPage,
    Revision,
    SaveGroup,
)

router = APIRouter(tags=["系统配置"])
ROOT = "/admin/settings"
PATH = ROOT + "/groups"


def readable(request: Request, admin: AdminAccount, group: Group) -> bool:
    resource = request.app.state.permission_resources[f"system.config.{group.code}.read"]
    return request.app.state.policy_manager.enforce(str(admin.id), resource.path, resource.method)


@router.get("/public/settings", summary="获取登录页及后台公开品牌参数")
async def public_settings(request: Request, session: DBSession) -> Basic:
    return Basic.model_validate(await service.runtime_values(request, session, BASIC))


@router.get(PATH, summary="查询可查看的系统配置组")
async def groups(
    request: Request,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.config.groups", "系统配置"))
    ],
) -> list[GroupInfo]:
    return [GroupInfo(code=g.code, label=g.label) for g in GROUPS if readable(request, admin, g)]


def register(group: Group) -> None:
    prefix = f"system.config.{group.code}"
    path = f"{PATH}/{group.code}"

    @router.get(path, summary=f"查看{group.label}")
    async def read(
        request: Request,
        session: DBSession,
        admin: Annotated[
            AdminAccount, Depends(require_admin_permission(prefix + ".read", "系统配置"))
        ],
    ) -> GroupDetail:
        revision = await service.version(session, group)
        return service.detail(
            request.app.state.settings, group, await service.overrides(session, group), revision
        )

    @router.put(path, summary=f"修改{group.label}")
    async def update(
        body: SaveGroup,
        request: Request,
        session: DBSession,
        admin: Annotated[
            AdminAccount, Depends(require_admin_permission(prefix + ".update", "系统配置"))
        ],
    ) -> GroupDetail:
        return await service.save(session, request, admin, group, body)

    @router.post(path + "/reset", summary=f"恢复默认{group.label}")
    async def reset(
        body: Revision,
        request: Request,
        session: DBSession,
        admin: Annotated[
            AdminAccount, Depends(require_admin_permission(prefix + ".reset", "系统配置"))
        ],
    ) -> GroupDetail:
        return await service.save(session, request, admin, group, body)


for definition in GROUPS:
    register(definition)


@router.get(ROOT + "/history", summary="查询配置变更记录")
async def history(
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.config.history", "系统配置"))
    ],
    group: str = Query(description="配置组编码"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页条数"),
) -> HistoryPage:
    if not any(g.code == group and readable(request, admin, g) for g in GROUPS):
        raise HTTPException(403, "无权查看此分组")
    query = select(ConfigHistory).where(ConfigHistory.group_code == group)
    total = await session.scalar(select(func.count()).select_from(query.subquery()))
    rows = await session.scalars(
        query.order_by(ConfigHistory.revision.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return HistoryPage(
        items=[HistoryItem.model_validate(r) for r in rows],
        total=total or 0,
        page=page,
        page_size=page_size,
    )
