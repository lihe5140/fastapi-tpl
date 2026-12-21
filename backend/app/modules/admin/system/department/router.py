from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select

from app.database.dependencies import DBSession
from app.modules.admin.system.account.models import AdminAccount
from app.modules.admin.system.department import service
from app.modules.admin.system.department.schemas import (
    DepartmentCreate,
    DepartmentOption,
    DepartmentPatch,
    DepartmentView,
    Leader,
    Status,
)
from app.modules.admin.system.policy.dependencies import require_admin_permission

router = APIRouter(tags=["部门管理"])


@router.get("/departments", summary="查询部门树及直接成员数")
async def tree(
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.department.list", "部门管理"))
    ],
    name: str = Query("", max_length=64, description="部门名称关键词"),
    status: Annotated[Status | None, Query(description="部门状态")] = None,
) -> list[DepartmentView]:
    return await service.views(session, name=name, status=status)


@router.get("/department-options", summary="查询分配部门选项")
async def options(
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.department.assign", "管理员账号"))
    ],
) -> list[DepartmentOption]:
    return service.options(await service.departments(session))


@router.get("/department-leaders", summary="查询可任命的部门负责人")
async def leaders(
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.department.leaders", "部门管理"))
    ],
) -> list[Leader]:
    rows = await session.execute(
        select(AdminAccount.id, AdminAccount.username)
        .where(AdminAccount.deleted_at.is_(None), AdminAccount.status == "active")
        .order_by(AdminAccount.username)
    )
    return [Leader.model_validate(row) for row in rows]


async def detail(session: DBSession, department_id: int) -> DepartmentView:
    rows = await service.views(session, detail_id=department_id)
    if not rows:
        raise HTTPException(404, "部门不存在")
    return rows[0]


@router.get("/departments/{department_id}", summary="查询部门详情")
async def read(
    department_id: int,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.department.detail", "部门管理"))
    ],
) -> DepartmentView:
    return await detail(session, department_id)


@router.post("/departments", summary="新增部门", status_code=201)
async def create(
    body: DepartmentCreate,
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.department.create", "部门管理"))
    ],
) -> DepartmentView:
    key = await service.mutate(session, request, admin, None, body)
    return await detail(session, key)


@router.patch("/departments/{department_id}", summary="修改部门")
async def update(
    department_id: int,
    body: DepartmentPatch,
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.department.update", "部门管理"))
    ],
) -> DepartmentView:
    await service.mutate(session, request, admin, department_id, body)
    return await detail(session, department_id)


@router.delete("/departments/{department_id}", summary="删除部门", status_code=204)
async def remove(
    department_id: int,
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.department.delete", "部门管理"))
    ],
) -> None:
    await service.mutate(session, request, admin, department_id, None)
