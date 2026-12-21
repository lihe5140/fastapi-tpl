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


@router.get(
    "/departments",
    summary="查询部门树及直接成员数",
    description=(
        "按名称和状态筛选部门，保留匹配节点的上级路径。"
        "成员数只统计直接归属该部门且未删除的管理员。"
    ),
)
async def tree(
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.department.list", "部门管理"))
    ],
    name: str = Query("", max_length=64, description="部门名称关键词"),
    status: Annotated[Status | None, Query(description="部门状态")] = None,
) -> list[DepartmentView]:
    return await service.views(session, name=name, status=status)


@router.get(
    "/department-options",
    summary="查询分配部门选项",
    description="返回用于分配部门的树形选项，包含部门状态，便于回显已有归属并区分停用部门。",
)
async def options(
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.department.assign", "管理员账号"))
    ],
) -> list[DepartmentOption]:
    return service.options(await service.departments(session))


@router.get(
    "/department-leaders",
    summary="查询可任命的部门负责人",
    description="按账号名称排序返回已启用且未删除的管理员 ID 和账号，供选择部门负责人。",
)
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


@router.get(
    "/departments/{department_id}",
    summary="查询部门详情",
    description="根据部门 ID 获取部门资料、负责人和直接成员数。部门不存在时返回 404。",
)
async def read(
    department_id: int,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.department.detail", "部门管理"))
    ],
) -> DepartmentView:
    return await detail(session, department_id)


@router.post(
    "/departments",
    summary="新增部门",
    status_code=201,
    description=(
        "创建顶级部门或指定上级部门，可选择启用中的管理员担任负责人。"
        "部门编码或同级名称重复时返回 409。"
    ),
)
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


@router.patch(
    "/departments/{department_id}",
    summary="修改部门",
    description=(
        "更新部门资料、上级、负责人或状态。"
        "不能移至自己或下级部门之下，仍有启用的子部门时不能停用。"
    ),
)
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


@router.delete(
    "/departments/{department_id}",
    summary="删除部门",
    status_code=204,
    description="删除没有子部门和直属成员的部门。仍有关联的子部门或管理员时返回 409。",
)
async def remove(
    department_id: int,
    request: Request,
    session: DBSession,
    admin: Annotated[
        AdminAccount, Depends(require_admin_permission("system.department.delete", "部门管理"))
    ],
) -> None:
    await service.mutate(session, request, admin, department_id, None)
