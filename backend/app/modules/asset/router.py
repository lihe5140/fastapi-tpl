from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.dependencies import get_db
from app.modules.admin_auth.models import AdminAccount
from app.modules.admin_policy.dependencies import require_admin_permission
from app.modules.asset.models import Asset
from app.modules.asset.schemas import AssetCreate, AssetPage, AssetResponse
from app.modules.system_log.service import add_operation_log

router = APIRouter(prefix="/admin/assets", tags=["资产登记"])


@router.get("", summary="分页查询资产")
async def list_assets(
    request: Request,
    admin: Annotated[AdminAccount, Depends(require_admin_permission())],
    session: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页记录数"),
    name: str = Query("", max_length=100, description="资产名称关键字"),
) -> AssetPage:
    filters = [Asset.name.contains(name, autoescape=True)] if name else []
    total = await session.scalar(select(func.count()).select_from(Asset).where(*filters))
    rows = await session.scalars(
        select(Asset)
        .where(*filters)
        .order_by(Asset.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return AssetPage(
        items=[AssetResponse.model_validate(row) for row in rows],
        total=total or 0,
        can_create=request.app.state.policy_manager.enforce(
            str(admin.id), request.url.path, "POST"
        ),
    )


@router.post("", status_code=201, summary="登记资产")
async def create_asset(
    body: AssetCreate,
    request: Request,
    admin: Annotated[AdminAccount, Depends(require_admin_permission())],
    session: Annotated[AsyncSession, Depends(get_db)],
) -> AssetResponse:
    asset = Asset(name=body.name)
    session.add(asset)
    await session.flush()
    add_operation_log(
        session,
        request,
        admin,
        module="asset",
        operation="create",
        description="登记资产",
        params={"id": asset.id},
        response_status=201,
    )
    await session.commit()
    return AssetResponse.model_validate(asset)
