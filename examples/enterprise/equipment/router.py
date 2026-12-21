from typing import Annotated

from app.modules.admin.equipment.models import Equipment
from app.modules.admin.equipment.schemas import EquipmentCreate, EquipmentPage, EquipmentResponse
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.database.dependencies import DBSession
from app.modules.admin.system.account.models import AdminAccount
from app.modules.admin.system.log.service import add_operation_log
from app.modules.admin.system.policy.dependencies import require_admin_permission

router = APIRouter(prefix="/equipment", tags=["设备台账"])


@router.get(
    "",
    summary="分页查询设备",
    description="按设备名称关键词筛选设备，按 ID 倒序返回分页记录、总数和当前管理员的登记权限。",
)
async def list_equipment(
    request: Request,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("equipment.list", "设备台账"))],
    session: DBSession,
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页记录数"),
    name: str = Query("", max_length=100, description="设备名称关键字"),
) -> EquipmentPage:
    filters = [Equipment.name.contains(name, autoescape=True)] if name else []
    total = await session.scalar(select(func.count()).select_from(Equipment).where(*filters))
    rows = await session.scalars(
        select(Equipment)
        .where(*filters)
        .order_by(Equipment.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return EquipmentPage(
        items=[EquipmentResponse.model_validate(row) for row in rows],
        total=total or 0,
        can_create=request.app.state.policy_manager.enforce(
            str(admin.id), request.url.path, "POST"
        ),
    )


@router.post(
    "",
    status_code=201,
    summary="登记设备",
    description="提交设备名称及唯一设备编号，登记成功后返回设备信息。编号已存在时返回 409。",
)
async def create_equipment(
    body: EquipmentCreate,
    request: Request,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("equipment.create", "设备台账"))
    ],
    session: DBSession,
) -> EquipmentResponse:
    equipment = Equipment(name=body.name, serial=body.serial)
    session.add(equipment)
    try:
        await session.flush()
    except IntegrityError as exc:
        await session.rollback()
        if exc.orig.args[0] != 1062:
            raise
        raise HTTPException(409, "设备编号已存在") from exc
    add_operation_log(
        session,
        request,
        admin,
        module="equipment",
        operation="create",
        description="登记设备",
        params={"id": equipment.id},
        response_status=201,
    )
    await session.commit()
    return EquipmentResponse.model_validate(equipment)
