from uuid import uuid4

from fastapi import HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.admin.system.account.models import AdminAccount, AdminProfile
from app.modules.admin.system.department.models import Department
from app.modules.admin.system.department.schemas import (
    DepartmentOption,
    DepartmentPatch,
    DepartmentView,
    Status,
)
from app.modules.admin.system.log.service import log_change
from app.modules.admin.system.policy.service import load_scope
from app.modules.shared.log.sanitizer import pick


async def departments(session: AsyncSession, *, lock: bool = False) -> dict[int, Department]:
    stmt = select(Department).order_by(Department.sort_order, Department.id)
    return {d.id: d for d in await session.scalars(stmt.with_for_update() if lock else stmt)}


def path(rows: dict[int, Department], key: int | None) -> list[int]:
    chain: list[int] = []
    while key is not None:
        if key in chain:
            raise HTTPException(409, "部门层级存在循环")
        if key not in rows:
            raise HTTPException(404, "部门不存在")
        chain.append(key)
        key = rows[key].parent_id
    return chain[::-1]


def label(rows: dict[int, Department], key: int | None) -> str | None:
    return " / ".join(rows[i].name for i in path(rows, key)) or None


def options(rows: dict[int, Department]) -> list[DepartmentOption]:
    nodes = {i: DepartmentOption.model_validate(d) for i, d in rows.items()}
    roots: list[DepartmentOption] = []
    for key, row in rows.items():
        siblings = nodes[row.parent_id].children if row.parent_id else roots
        siblings.append(nodes[key])
    return roots


async def views(
    session: AsyncSession,
    *,
    name: str = "",
    status: Status | None = None,
    detail_id: int | None = None,
) -> list[DepartmentView]:
    rows = await departments(session)
    keep: set[int] = set()
    for row in rows.values():
        if detail_id is not None:
            if row.id == detail_id:
                keep.add(row.id)
        elif name.strip().casefold() in row.name.casefold() and (
            not status or status == row.status
        ):
            keep.update(path(rows, row.id))
    if not keep:
        return []
    counts = dict(
        (
            await session.execute(
                select(AdminProfile.department_id, func.count())
                .join(AdminAccount, AdminAccount.id == AdminProfile.admin_id)
                .where(AdminAccount.deleted_at.is_(None), AdminProfile.department_id.in_(keep))
                .group_by(AdminProfile.department_id)
            )
        )
        .tuples()
        .all()
    )
    leaders = dict(
        (
            await session.execute(
                select(AdminAccount.id, AdminAccount.username).where(
                    AdminAccount.id.in_([rows[i].leader_id for i in keep if rows[i].leader_id])
                )
            )
        )
        .tuples()
        .all()
    )
    nodes = {i: DepartmentView.model_validate(rows[i]) for i in keep}
    roots: list[DepartmentView] = []
    for i, row in rows.items():
        if i not in keep:
            continue
        node = nodes[i]
        node.member_count = counts.get(i, 0)
        node.leader_name = leaders.get(row.leader_id) if row.leader_id else None
        siblings = nodes[row.parent_id].children if row.parent_id in keep else roots
        siblings.append(node)
    return roots


async def protect_leader(session: AsyncSession, account_id: int) -> None:
    name = await session.scalar(
        select(Department.name).where(Department.leader_id == account_id).limit(1).with_for_update()
    )
    if name:
        raise HTTPException(409, f"请先移交或清空「{name}」的负责人")


async def mutate(
    session: AsyncSession,
    request: Request,
    admin: AdminAccount,
    department_id: int | None,
    body: DepartmentPatch | None,
) -> int:
    action = "delete" if body is None else "create" if department_id is None else "update"
    # 与账号写入共用角色锁顺序，避免并发移动成环、负责人失效或分配到停用部门。
    scope = await load_scope(session, admin.id, lock=True)
    scope.require(request, "system.department." + action)
    rows = await departments(session, lock=True)
    if department_id is not None:
        if department_id not in rows:
            raise HTTPException(404, "部门不存在")
        row = rows[department_id]
    else:
        row = Department(code="dept_" + uuid4().hex, status="active")
    fields = {"code", "name", "sort_order", "parent_id", "leader_id", "status", "phone", "email"}
    before = {} if action == "create" else pick(row, fields)
    children = [d for d in rows.values() if d.parent_id == department_id] if department_id else []
    if body is None:
        if children:
            raise HTTPException(409, "请先移除下级部门")
        if await session.scalar(
            select(AdminProfile.id)
            .where(AdminProfile.department_id == department_id)
            .limit(1)
            .with_for_update()
        ):
            raise HTTPException(409, "部门仍有成员，请先移出全部成员")
        await session.delete(row)
    else:
        previous = row.parent_id
        for key, value in body.model_dump(exclude_unset=True).items():
            setattr(row, key, value)
        chain = path(rows, row.parent_id)
        if department_id in chain:
            raise HTTPException(409, "上级部门不能是自身或下级部门")
        if (department_id is None or row.parent_id != previous or row.status == "active") and any(
            rows[i].status != "active" for i in chain
        ):
            raise HTTPException(409, "上级部门已停用")
        if row.status == "disabled" and any(child.status == "active" for child in children):
            raise HTTPException(409, "请先停用所有下级部门")
        if row.leader_id:
            leader = await session.get(
                AdminAccount, row.leader_id, with_for_update=True, populate_existing=True
            )
            if not leader or leader.deleted_at or leader.status != "active":
                raise HTTPException(422, "请选择启用中的管理员作为负责人")
        session.add(row)
    try:
        await session.flush()
    except IntegrityError as exc:
        if exc.orig and exc.orig.args[:1] == (1062,):
            raise HTTPException(409, "部门编码或同级名称已存在") from exc
        raise
    await log_change(
        session,
        request,
        admin,
        module="department",
        body=pick(body, fields),
        before=before,
        after=pick(row, fields) if body else None,
        operation=action,
        description={"create": "新增部门", "update": "修改部门", "delete": "删除部门"}[action]
        + row.name,
        params={"department_id": row.id, "parent_id": row.parent_id, "leader_id": row.leader_id},
        response_status={"create": 201, "update": 200, "delete": 204}[action],
    )
    await session.commit()
    return row.id
