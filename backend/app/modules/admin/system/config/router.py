from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, select

from app.database.dependencies import DBSession
from app.modules.admin.system.account.models import AdminAccount
from app.modules.admin.system.config import service
from app.modules.admin.system.policy.dependencies import require_admin_permission
from app.modules.shared.config.models import ConfigHistory
from app.modules.shared.config.registry import GROUPS, Group
from app.modules.shared.config.schemas import (
    GroupDetail,
    GroupInfo,
    HistoryItem,
    HistoryPage,
    Revision,
    SaveGroup,
)
from app.modules.shared.config.service import overrides, version

router = APIRouter(tags=["系统配置"])
ROOT = "/settings"
PATH = ROOT + "/groups"


def readable(request: Request, admin: AdminAccount, group: Group) -> bool:
    resource = request.app.state.permission_resources[f"system.config.{group.code}.read"]
    return request.app.state.policy_manager.enforce(str(admin.id), resource.path, resource.method)


@router.get(
    PATH,
    summary="查询可查看的系统配置组",
    description=(
        "按当前管理员的读取权限筛选配置组，"
        "返回组编码和名称。具体参数请通过对应的分组接口读取。"
    ),
)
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

    @router.get(
        path,
        summary=f"查看{group.label}",
        description=(
            f"读取{group.label}的生效值、字段定义和修订号，"
            "并标明由部署环境锁定的字段和已覆盖的默认值。"
        ),
    )
    async def read(
        request: Request,
        session: DBSession,
        admin: Annotated[
            AdminAccount, Depends(require_admin_permission(prefix + ".read", "系统配置"))
        ],
    ) -> GroupDetail:
        revision = await version(session, group)
        return service.detail(
            request.app.state.settings, group, await overrides(session, group), revision
        )

    @router.put(
        path,
        summary=f"修改{group.label}",
        description=(
            f"提交当前修订号和需要修改的{group.label}字段。"
            "修改锁定字段返回 403，修订号过期返回 409。"
        ),
    )
    async def update(
        body: SaveGroup,
        request: Request,
        session: DBSession,
        admin: Annotated[
            AdminAccount, Depends(require_admin_permission(prefix + ".update", "系统配置"))
        ],
    ) -> GroupDetail:
        return await service.save(session, request, admin, group, body)

    @router.post(
        path + "/reset",
        summary=f"恢复默认{group.label}",
        description=(
            f"提交当前修订号，移除{group.label}中可重置的配置覆盖值并返回生效结果。"
            "修订号过期时返回 409。"
        ),
    )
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


@router.get(
    ROOT + "/history",
    summary="查询配置变更记录",
    description="按配置组编码分页查询变更记录，按修订号从新到旧排列。还需具备该组的读取权限。",
)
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
