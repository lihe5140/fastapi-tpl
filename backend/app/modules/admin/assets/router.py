from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from app.core.errors import BusinessError
from app.core.time import china_now
from app.database.dependencies import DBSession
from app.modules.admin.assets import service
from app.modules.admin.assets.schemas import (
    AssetCreate,
    AssetDetail,
    AssetPage,
    AssetQuery,
    AssetResponse,
    AssetStatusChange,
)
from app.modules.admin.system.account.models import AdminAccount
from app.modules.admin.system.policy.dependencies import require_admin_permission


async def enabled(request: Request) -> None:
    if not request.app.state.settings.assets_enabled:
        raise BusinessError(404, "ASSETS_DISABLED", "资产示例未启用")


router = APIRouter(prefix="/assets", tags=["资产登记"], dependencies=[Depends(enabled)])


@router.get("", summary="分页查询资产")
async def list_assets(
    request: Request,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("assets.list", "资产登记"))],
    session: DBSession,
    query: Annotated[AssetQuery, Query()],
) -> AssetPage:
    rows, total = await service.listing(request, session, admin, query)
    return AssetPage(
        items=[AssetResponse.model_validate(row) for row in rows],
        total=total,
        page=query.page,
        page_size=query.page_size,
        can_create=request.app.state.policy_manager.enforce(
            str(admin.id), request.url.path, "POST"
        ),
    )


@router.post("", status_code=201, summary="登记资产")
async def create_asset(
    body: AssetCreate,
    request: Request,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("assets.create", "资产登记"))],
    session: DBSession,
) -> AssetResponse:
    return AssetResponse.model_validate(await service.save(request, session, admin, body))


@router.post("/batch-status", status_code=204, summary="批量启停资产")
async def change_status(
    body: AssetStatusChange,
    request: Request,
    session: DBSession,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("assets.status", "资产登记"))],
) -> None:
    rows = await service.records(request, session, admin, body.ids)
    for row in rows:
        row.status = body.status
        row.updated_by = admin.id
        row.updated_at = china_now()
    service.audit(session, request, admin, "status", [row.id for row in rows], body.status)
    await session.commit()


@router.get("/{asset_id}", summary="查看资产详情")
async def get_asset(
    asset_id: int,
    request: Request,
    session: DBSession,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("assets.detail", "资产登记"))],
) -> AssetDetail:
    (row,) = await service.records(request, session, admin, [asset_id], lock=False)
    return await service.detail(session, row, admin)


@router.put("/{asset_id}", summary="编辑资产")
async def edit_asset(
    asset_id: int,
    body: AssetCreate,
    request: Request,
    session: DBSession,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("assets.update", "资产登记"))],
) -> AssetResponse:
    (row,) = await service.records(request, session, admin, [asset_id])
    return AssetResponse.model_validate(await service.save(request, session, admin, body, row))


@router.delete("/{asset_id}", status_code=204, summary="删除资产")
async def delete_asset(
    asset_id: int,
    request: Request,
    session: DBSession,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("assets.delete", "资产登记"))],
) -> None:
    (row,) = await service.records(request, session, admin, [asset_id])
    row.deleted_at = china_now()
    row.updated_by = admin.id
    await service.bind(session, row, admin, None)
    service.audit(session, request, admin, "delete", [asset_id])
    await session.commit()
