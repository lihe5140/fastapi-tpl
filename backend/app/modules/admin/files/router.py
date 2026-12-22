from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, UploadFile
from sqlalchemy import func, select
from starlette.concurrency import run_in_threadpool

from app.core.time import china_now
from app.database.dependencies import DBSession
from app.infrastructure.storage.factory import resolve
from app.modules.admin.system.account.models import AdminAccount
from app.modules.admin.system.log.service import log_change
from app.modules.admin.system.policy.dependencies import require_admin_permission
from app.modules.shared.files import service
from app.modules.shared.files.models import FileReference, StoredFile
from app.modules.shared.files.schemas import Detail, FileInfo, Filters, Page
from app.modules.shared.files.validation import IMAGES, MB, extension, image_bytes, validate

router = APIRouter(prefix="/files")


async def page(
    request: Request, session: DBSession, admin: AdminAccount, q: Filters, status: str
) -> Page:
    conditions = list(service.owned(admin.id, status, owner_type="admin"))
    if q.name:
        conditions.append(StoredFile.original_name.contains(q.name, autoescape=True))
    if q.category:
        conditions.append(StoredFile.category == q.category)
    if q.storage_name:
        conditions.append(StoredFile.storage_name == q.storage_name)
    if q.start:
        conditions.append(StoredFile.created_at >= q.start)
    if q.end:
        conditions.append(StoredFile.created_at <= q.end)
    total = await session.scalar(select(func.count()).select_from(StoredFile).where(*conditions))
    order = StoredFile.deleted_at if status == "deleted" else StoredFile.created_at
    rows = await session.scalars(
        select(StoredFile)
        .where(*conditions)
        .order_by(order.desc(), StoredFile.id.desc())
        .offset((q.page - 1) * q.page_size)
        .limit(q.page_size)
    )
    return Page(
        items=[FileInfo.model_validate(r) for r in rows],
        total=total or 0,
        page=q.page,
        page_size=q.page_size,
        uploader=admin.username,
        retention_days=(await service.limits(request, session)).file_recycle_retention_days,
    )


@router.get(
    "",
    summary="查询本人文件",
    description="分页查询当前管理员未回收的私有文件，可按文件名、类别、存储实例和上传时间筛选。",
)
async def files(
    request: Request,
    session: DBSession,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("files.list", "文件管理"))],
    q: Annotated[Filters, Query()],
) -> Page:
    return await page(request, session, admin, q, "active")


@router.get(
    "/recycle",
    summary="查询本人回收站",
    description="分页查询当前管理员已回收的文件，按回收时间倒序排列，并返回回收站保留天数。",
)
async def recycle(
    request: Request,
    session: DBSession,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("files.recycle", "文件管理"))],
    q: Annotated[Filters, Query()],
) -> Page:
    return await page(request, session, admin, q, "deleted")


@router.get(
    "/limits",
    summary="查询上传限制",
    description="返回当前上传开关、允许的文件格式、批量数量限制以及文件和图片的大小上限。",
)
async def limits(
    request: Request,
    session: DBSession,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("files.limits", "文件管理"))],
) -> dict:
    config = await service.limits(request, session)
    return config.model_dump(
        include={"enabled", "formats", "batch_limit", "image_max_size_mb", "file_max_size_mb"}
    )


@router.post(
    "/upload",
    status_code=201,
    summary="上传私有文件",
    description=(
        "通过 multipart/form-data 的 file 字段上传单个私有文件并返回文件信息。"
        "格式不允许时返回 422，超过大小限制时返回 413。"
    ),
)
async def upload(
    request: Request,
    session: DBSession,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("files.upload", "文件管理"))],
    file: UploadFile,
) -> FileInfo:
    config = await service.allow(request, session, admin.id, owner_type="admin")
    name = (file.filename or "").strip()
    ext = extension(name)
    if ext not in config.formats:
        raise HTTPException(422, "未允许此文件格式")
    limit = config.file_max_size_mb
    if ext in IMAGES:
        limit = min(limit, config.image_max_size_mb)
    data = await file.read(limit * MB + 1)
    if len(data) > limit * MB:
        raise HTTPException(413, f"文件大小不能超过 {limit} MB")
    mime = await run_in_threadpool(validate, data, ext)
    async with service.store(
        session,
        request.app.state.settings,
        config.storage_default,
        admin.id,
        name,
        data,
        ext,
        mime,
        "image" if ext in IMAGES else "document",
        owner_type="admin",
    ) as row:
        await log_change(
            session,
            request,
            admin,
            module="files",
            operation="upload",
            body={"size": row.size, "extension": row.extension, "category": row.category},
            after={"status": row.status},
            description="上传文件",
            params={"code": row.file_code},
            response_status=201,
        )
        await session.commit()
    return FileInfo.model_validate(row)


@router.get(
    "/{code}/detail",
    summary="查询本人文件详情",
    description="通过文件标识读取当前管理员的有效文件元数据。下载文件内容请使用下载接口。",
)
async def detail(
    code: str,
    session: DBSession,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("files.detail", "文件管理"))],
) -> Detail:
    return Detail.model_validate(await service.find(session, admin.id, code, owner_type="admin"))


@router.get(
    "/{code}/references",
    summary="查询本人文件引用",
    description="查询本人文件在个人中心头像或业务附件中的引用情况，便于回收前确认需解除的关联。",
)
async def references(
    code: str,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("files.references", "文件管理"))
    ],
) -> list[str]:
    row = await service.find(session, admin.id, code, owner_type="admin")
    refs = await session.scalars(
        select(FileReference.business_type).where(FileReference.file_id == row.id)
    )
    return ["个人中心头像" if ref == "admin_profile" else "业务附件" for ref in refs]


@router.get(
    "/{code}/download",
    summary="下载本人文件",
    description="通过文件标识下载当前管理员的有效文件。成功时返回文件二进制内容和下载文件名。",
)
async def download(
    code: str,
    request: Request,
    session: DBSession,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("files.download", "文件管理"))],
) -> Response:
    row = await service.find(session, admin.id, code, owner_type="admin")
    data = await service.read(request.app.state.settings, row)
    return Response(
        data,
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": "attachment; filename*=UTF-8''"
            + quote(row.original_name, safe=""),
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store",
        },
    )


@router.get(
    "/{code}/preview",
    summary="预览本人图片",
    description="读取本人图片并返回 WebP 预览内容。非图片文件返回 422。",
)
async def preview(
    code: str,
    request: Request,
    session: DBSession,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("files.preview", "文件管理"))],
) -> Response:
    row = await service.find(session, admin.id, code, owner_type="admin")
    if row.extension not in IMAGES:
        raise HTTPException(422, "仅图片可预览")
    data = await service.read(request.app.state.settings, row)
    quality = (await service.limits(request, session)).image_quality
    result = await run_in_threadpool(image_bytes, data, [row.extension], quality=quality)
    return Response(result, media_type="image/webp", headers={"Cache-Control": "private, no-store"})


@router.delete(
    "/{code}",
    status_code=204,
    summary="移入回收站",
    description="将本人文件标记为已回收，保留期内可申请恢复。仍有业务引用时返回 409。",
)
async def remove(
    code: str,
    request: Request,
    session: DBSession,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("files.delete", "文件管理"))],
) -> None:
    row = await service.find(session, admin.id, code, lock=True, owner_type="admin")
    if await service.referenced(session, row):
        raise HTTPException(409, "文件仍在使用，请先解除业务引用")
    old_status = row.status
    row.status = "deleted"
    row.deleted_at = china_now()
    await log_change(
        session,
        request,
        admin,
        module="files",
        operation="delete",
        description="移入回收站",
        params={"code": code},
        before={"status": old_status},
        after={"status": row.status},
        response_status=204,
    )
    await session.commit()


@router.post(
    "/{code}/restore",
    summary="恢复已回收文件",
    description="按文件标识恢复本人回收站中的文件并返回文件信息。原文件已丢失时返回 409。",
)
async def restore(
    code: str,
    request: Request,
    session: DBSession,
    admin: Annotated[AdminAccount, Depends(require_admin_permission("files.restore", "文件管理"))],
) -> FileInfo:
    row = await service.find(session, admin.id, code, "deleted", lock=True, owner_type="admin")
    driver = resolve(request.app.state.settings, row.storage_name, row.storage_type)
    if not await run_in_threadpool(driver.exists, row.object_key):
        raise HTTPException(409, "原文件缺失，无法恢复")
    old_status = row.status
    row.status = "active"
    row.deleted_at = None
    await log_change(
        session,
        request,
        admin,
        module="files",
        operation="restore",
        description="恢复文件",
        params={"code": code},
        before={"status": old_status},
        after={"status": row.status},
    )
    await session.commit()
    return FileInfo.model_validate(row)
