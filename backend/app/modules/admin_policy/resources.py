import re
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from typing import Any

from fastapi import FastAPI, routing
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import SessionFactory
from app.modules.admin_policy.changes import _bump_policy_revision, publish_revision
from app.modules.admin_policy.dependencies import AdminPermission
from app.modules.admin_policy.models import AdminApiResource, CasbinRule, PolicyRevision
from app.modules.admin_policy.schemas import SyncResult
from app.modules.system_log.models import OperationLog

MENU_POLICY_ACTION = "MENU"


def menu_policy_path(code: str) -> str:
    """Return the Casbin resource used to grant visibility for one menu."""
    return f"/__menu__/{code}"


def keymatch_path(path: str) -> str:
    """Convert FastAPI's ``{parameter}`` route syntax to Casbin keyMatch2 syntax."""
    result = []
    index = 0
    while index < len(path):
        if path[index] == "{":
            end = path.find("}", index + 1)
            if end > index:
                result.append(":" + path[index + 1 : end])
                index = end + 1
                continue
        result.append(path[index])
        index += 1
    return "".join(result)


@dataclass(frozen=True)
class PermissionResource:
    code: str
    group_name: str
    module: str
    method: str
    path: str
    name: str
    description: str
    status: str = "active"


def discover_resources(app: FastAPI) -> dict[str, PermissionResource]:
    # FastAPI 0.168 uses lazy router inclusion. Earlier releases flatten app.routes.
    routes: Iterable[Any] = getattr(routing, "iter_route_contexts", iter)(app.routes)
    resources = {}
    keys = set()
    for route in routes:
        if not hasattr(route, "dependant"):
            continue
        for dependency in route.dependant.dependencies:
            permission = dependency.call
            if not isinstance(permission, AdminPermission):
                continue
            code, group = permission.code, permission.group
            if len(route.methods) != 1 or not re.fullmatch(r"[a-z][a-z0-9_.]{1,127}", code):
                raise ValueError(f"Invalid permission declaration: {code}")
            method = next(iter(route.methods))
            path = route.path_format
            key = (method, path)
            if code in resources or key in keys:
                raise ValueError(f"Duplicate permission: {code} {key}")
            keys.add(key)
            resources[code] = PermissionResource(
                code,
                group,
                code.split(".")[0],
                method,
                path,
                route.summary or route.name,
                (route.description or "")[:500],
            )
    if not resources:
        raise ValueError("No protected API resources found")
    return resources


async def sync_resources(
    session: AsyncSession, resources: dict[str, PermissionResource], *, check_only: bool = False
) -> SyncResult:
    result = SyncResult()
    query = select(AdminApiResource).order_by(AdminApiResource.id)
    if not check_only:
        query = query.with_for_update()
    rows = {row.code: row for row in await session.scalars(query)}
    removed = set()
    for code, row in rows.items():
        resource = resources.get(code)
        if row.status == "active" and (
            not resource or (resource.method, resource.path) != (row.method, row.path)
        ):
            removed.add((row.method, keymatch_path(row.path)))
            if not resource:
                result.retired += 1
                if not check_only:
                    row.status = "inactive"

    for code, resource in resources.items():
        values = asdict(resource)
        current = rows.get(code)
        if not current:
            result.created += 1
            if not check_only:
                session.add(AdminApiResource(**values))
        elif any(getattr(current, key) != value for key, value in values.items()):
            result.updated += 1
            if not check_only:
                for key, value in values.items():
                    setattr(current, key, value)

    if check_only:
        return result

    await session.flush()
    if removed:
        rules = await session.scalars(
            select(CasbinRule)
            .where(
                CasbinRule.ptype == "p",
                CasbinRule.v0 != "super_admin",
                CasbinRule.v2 != MENU_POLICY_ACTION,
            )
            .with_for_update()
        )
        for rule in rules:
            if (rule.v2, rule.v1) in removed:
                await session.delete(rule)
                result.revoked += 1
        if result.revoked:
            await _bump_policy_revision(session)
    return result


async def initialize_resources(app: FastAPI, redis, *, check_only: bool) -> SyncResult:
    async with SessionFactory() as session:
        result = await sync_resources(
            session, app.state.permission_resources, check_only=check_only
        )
        if not any(result.model_dump().values()):
            return result
        if check_only:
            raise RuntimeError(f"权限目录与路由不一致，请先执行 ./run.sh sync-resources ({result})")
        session.add(
            OperationLog(
                account_type="system",
                account_id=0,
                username="system",
                module="admin_policy",
                operation="sync_resources",
                description="同步 API 权限资源",
                request_method="SYSTEM",
                request_path="sync-resources",
                request_params=result.model_dump(),
                response_status=200,
                duration_ms=0,
                result="success",
            )
        )
        revision = await session.get(PolicyRevision, 1) if result.revoked else None
        await session.commit()
        if revision:
            await publish_revision(redis, revision.version)
        return result
