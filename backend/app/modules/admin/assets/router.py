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


router = APIRouter(prefix="/assets", dependencies=[Depends(enabled)])


@router.get(
    "",
    summary="分页查询资产",
    description=(
        "在当前数据范围内按名称、部门、分类、状态和创建日期筛选资产，"
        "返回分页记录、总数及登记权限。日期按北京时间计算。"
    ),
)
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


@router.post(
    "",
    status_code=201,
    summary="登记资产",
    description=(
        "提交资产名称，可同时指定启用的部门、分类及本人上传的私有附件。成功后返回新资产及其编号。"
    ),
)
async def create_asset(
    body: AssetCreate,
    request: Request,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("assets.create", "资产登记"))],
    session: DBSession,
) -> AssetResponse:
    return AssetResponse.model_validate(await service.save(request, session, admin, body))


@router.post(
    "/batch-status",
    status_code=204,
    summary="批量启停资产",
    description=(
        "一次提交 1 至 100 个资产 ID 和目标状态。"
        "任一资产不存在或超出可访问范围时返回 404，整批不修改。"
    ),
)
async def change_status(
    body: AssetStatusChange,
    request: Request,
    session: DBSession,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("assets.status", "资产登记"))],
) -> None:
    rows = await service.records(request, session, admin, body.ids)
    before = {str(row.id): row.status for row in rows}
    for row in rows:
        row.status = body.status
        row.updated_by = admin.id
        row.updated_at = china_now()
    await service.audit(
        session,
        request,
        admin,
        "status",
        [row.id for row in rows],
        body.status,
        body={"ids": body.ids, "status": body.status},
        before=before,
        after={str(row.id): row.status for row in rows},
    )
    await session.commit()


@router.get(
    "/{asset_id}",
    summary="查看资产详情",
    description="按 ID 查询可见资产及附件关联状态。仅附件上传者可查看文件标识和原文件名。",
)
async def get_asset(
    asset_id: int,
    request: Request,
    session: DBSession,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("assets.detail", "资产登记"))],
) -> AssetDetail:
    (row,) = await service.records(request, session, admin, [asset_id], lock=False)
    return await service.detail(session, row, admin)


@router.put(
    "/{asset_id}",
    summary="编辑资产",
    description=(
        "提交资产名称和需要调整的部门、分类或附件。省略可选字段保留原值，传入 null 清除对应关联。"
    ),
)
async def edit_asset(
    asset_id: int,
    body: AssetCreate,
    request: Request,
    session: DBSession,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("assets.update", "资产登记"))],
) -> AssetResponse:
    (row,) = await service.records(request, session, admin, [asset_id])
    return AssetResponse.model_validate(await service.save(request, session, admin, body, row))


@router.delete(
    "/{asset_id}",
    status_code=204,
    summary="删除资产",
    description=(
        "软删除可访问的资产并解除附件引用，保留文件本身。资产不存在或超出访问范围时返回 404。"
    ),
)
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
    await service.audit(
        session,
        request,
        admin,
        "delete",
        [asset_id],
        before=service.pick(row, service.AUDIT_FIELDS),
    )
    await session.commit()
