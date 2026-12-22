from datetime import datetime, time

from fastapi import Request
from sqlalchemy import ColumnElement, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import BusinessError
from app.core.pagination import paginate
from app.core.time import china_now
from app.modules.admin.assets.models import Asset
from app.modules.admin.assets.schemas import AssetCreate, AssetDetail, AssetQuery
from app.modules.admin.system.account.models import AdminAccount
from app.modules.admin.system.department.models import Department
from app.modules.admin.system.log.service import log_change
from app.modules.shared.dict.service import options
from app.modules.shared.files.models import FileReference, StoredFile
from app.modules.shared.files.service import find
from app.modules.shared.log.sanitizer import pick

AUDIT_FIELDS = {"name", "department_id", "category", "status"}


def scoped(request: Request, admin: AdminAccount):
    stmt = select(Asset).where(Asset.deleted_at.is_(None))
    if request.app.state.settings.asset_data_scope == "self":
        stmt = stmt.where(Asset.created_by == admin.id)
    return stmt


async def listing(request: Request, session: AsyncSession, admin: AdminAccount, q: AssetQuery):
    stmt = scoped(request, admin)
    if q.name:
        stmt = stmt.where(Asset.name.contains(q.name, autoescape=True))
    if q.status:
        stmt = stmt.where(Asset.status == q.status)
    if q.department_id:
        stmt = stmt.where(Asset.department_id == q.department_id)
    if q.category:
        stmt = stmt.where(Asset.category == q.category)
    if q.created_from:
        stmt = stmt.where(Asset.created_at >= datetime.combine(q.created_from, time.min))
    if q.created_to:
        stmt = stmt.where(Asset.created_at <= datetime.combine(q.created_to, time.max))
    column = {
        "id": Asset.id,
        "name": Asset.name,
        "created_at": Asset.created_at,
        "updated_at": Asset.updated_at,
    }[q.sort_by]
    order: list[ColumnElement] = [column.asc() if q.sort_order == "asc" else column.desc()]
    if q.sort_by != "id":
        order.append(Asset.id.desc())
    return await paginate(session, stmt, q, order)


async def records(
    request: Request,
    session: AsyncSession,
    admin: AdminAccount,
    ids: list[int],
    *,
    lock: bool = True,
) -> list[Asset]:
    stmt = scoped(request, admin).where(Asset.id.in_(ids)).order_by(Asset.id)
    rows = list(await session.scalars(stmt.with_for_update() if lock else stmt))
    if len(rows) != len(set(ids)):
        raise BusinessError(404, "ASSET_NOT_FOUND", "资产不存在或无权访问")
    return rows


def attachment(asset_id: int):
    return select(FileReference).where(
        FileReference.business_type == "asset",
        FileReference.business_id == asset_id,
        FileReference.field_name == "attachment",
    )


async def detail(session: AsyncSession, asset: Asset, admin: AdminAccount) -> AssetDetail:
    result = AssetDetail.model_validate(asset)
    ref = await session.scalar(attachment(asset.id))
    if ref:
        result.has_attachment = True
        file = await session.get(StoredFile, ref.file_id)
        if file and file.uploader_type == "admin" and file.uploader_id == admin.id:
            result.file_code = file.file_code
            result.filename = file.original_name
    return result


async def bind(session: AsyncSession, asset: Asset, admin: AdminAccount, code: str | None) -> None:
    file = await find(session, admin.id, code, lock=True, owner_type="admin") if code else None
    ref = await session.scalar(attachment(asset.id).with_for_update())
    if ref:
        if file:
            ref.file_id = file.id
        else:
            await session.delete(ref)
    elif file:
        session.add(
            FileReference(
                file_id=file.id,
                business_type="asset",
                business_id=asset.id,
                field_name="attachment",
            )
        )


async def save(
    request: Request,
    session: AsyncSession,
    admin: AdminAccount,
    body: AssetCreate,
    asset: Asset | None = None,
) -> Asset:
    creating = asset is None
    before = pick(asset, AUDIT_FIELDS)
    if asset is None:
        asset = Asset(name=body.name, created_by=admin.id, status="active")
        session.add(asset)
    asset.name = body.name
    asset.updated_by = admin.id
    asset.updated_at = china_now()

    def require(path: str, method: str = "GET") -> None:
        if not request.app.state.policy_manager.enforce(
            str(admin.id), "/api/v1/admin/" + path, method
        ):
            raise BusinessError(403, "ASSET_FIELD_FORBIDDEN", "没有关联该字段的权限")

    if "department_id" in body.model_fields_set and body.department_id != asset.department_id:
        require("department-options")
        if body.department_id is not None:
            dep = await session.get(Department, body.department_id, with_for_update=True)
            if not dep or dep.status != "active":
                raise BusinessError(422, "ASSET_DEPARTMENT_INVALID", "请选择启用的部门")
        asset.department_id = body.department_id
    if "category" in body.model_fields_set and body.category != asset.category:
        require("dictionaries/asset_category")
        if body.category and body.category not in {
            str(x.value) for x in (await options(session, ["asset_category"]))["asset_category"]
        }:
            raise BusinessError(422, "ASSET_CATEGORY_INVALID", "请选择启用的资产分类")
        asset.category = body.category
    await session.flush()
    if "file_code" in body.model_fields_set and (body.file_code or not creating):
        require("files")
        old_ref = await session.scalar(attachment(asset.id))
        if old_ref:
            before["file_id"] = old_ref.file_id
        await bind(session, asset, admin, body.file_code)
        await session.flush()
    await session.refresh(asset)
    after = pick(asset, AUDIT_FIELDS)
    if "file_code" in body.model_fields_set:
        current = await session.scalar(attachment(asset.id))
        after["file_id"] = current.file_id if current else None
    await audit(
        session,
        request,
        admin,
        "create" if creating else "update",
        [asset.id],
        body=pick(body, AUDIT_FIELDS),
        before=before,
        after=after,
    )
    await session.commit()
    return asset


async def audit(
    session: AsyncSession,
    request: Request,
    admin: AdminAccount,
    operation: str,
    ids: list[int],
    status: str | None = None,
    *,
    body: dict | None = None,
    before: dict | None = None,
    after: dict | None = None,
) -> None:
    label = {
        "create": "登记资产",
        "update": "编辑资产",
        "delete": "删除资产",
        "status": "变更资产状态",
    }
    await log_change(
        session,
        request,
        admin,
        module="asset",
        body=body,
        before=before,
        after=after,
        business_id=ids[0] if len(ids) == 1 else None,
        operation=operation,
        description=label[operation],
        params={"ids": ids, "status": status} if status else {"id": ids[0]},
        response_status={"create": 201, "update": 200}.get(operation, 204),
    )
