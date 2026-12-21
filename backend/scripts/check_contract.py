"""Freeze or compare the API, model and authorization contract without running startup."""

import argparse
import asyncio
import hashlib
import json
from dataclasses import asdict
from pathlib import Path

from fastapi.routing import iter_route_contexts
from sqlalchemy import text
from sqlalchemy.dialects.mysql import dialect
from sqlalchemy.schema import CreateIndex, CreateTable

from app.database import models as _models  # noqa: F401
from app.database.base import Base, table_name
from app.database.session import engine
from app.main import app
from app.modules.admin.permissions import ACTIONS, BASE_APIS, PROTECTED_CATALOGS

TABLES = (
    "admin_api_resources",
    "admin_menu",
    "admin_role",
    "casbin_rule",
    "policy_revision",
    "alembic_version",
)


def digest(value: object) -> str:
    content = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(content.encode()).hexdigest()


def code_contract() -> dict:
    routes = {}
    for route in iter_route_contexts(app.routes):
        if not hasattr(route, "dependant"):
            continue
        for method in route.methods:
            key = f"{method} {route.path_format}"
            if key in routes:
                raise ValueError(f"重复路由 {key}")
            routes[key] = [
                getattr(dep.call, "__name__", type(dep.call).__name__)
                for dep in route.dependant.dependencies
            ]
    mysql = dialect()
    return {
        "routes": routes,
        "openapi": digest(app.openapi()),
        "resources": {
            code: asdict(resource) for code, resource in app.state.permission_resources.items()
        },
        "actions": ACTIONS,
        "base": sorted(BASE_APIS),
        "catalogs": sorted(PROTECTED_CATALOGS),
        "models": {
            name: digest(
                sorted(
                    str(stmt.compile(dialect=mysql))
                    for stmt in [
                        CreateTable(table),
                        *(CreateIndex(index) for index in table.indexes),
                    ]
                )
            )
            for name, table in Base.metadata.tables.items()
        },
    }


async def database_contract() -> dict[str, str]:
    # Keep role memberships and other installation-specific data out of the snapshot.
    async with engine.connect() as connection:
        hashes = {}
        for table in TABLES:
            physical = table if table == "alembic_version" else table_name(table)
            result = await connection.execute(text(f"SELECT * FROM `{physical}`"))
            hashes[table] = digest(sorted(digest(dict(row)) for row in result.mappings()))
        return hashes


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--freeze", type=Path, help="创建新快照，拒绝覆盖已有文件")
    mode.add_argument("--compare", type=Path, help="检查代码及同一数据库是否与快照一致")
    args = parser.parse_args()
    current = code_contract()
    try:
        current["database"] = await database_contract()
    finally:
        await engine.dispose()
    data = json.dumps(current, indent=2, ensure_ascii=False, sort_keys=True)
    if args.freeze:
        with args.freeze.open("x", encoding="utf-8") as file:
            file.write(data + "\n")
        print(f"已保存基线 {args.freeze}")
        return
    original = json.loads(args.compare.read_text(encoding="utf-8"))
    current = json.loads(data)
    if original != current:
        for name in sorted(original.keys() | current.keys()):
            before, after = original.get(name), current.get(name)
            if before == after:
                continue
            print(f"差异 {name}")
            if isinstance(before, dict) and isinstance(after, dict):
                for key in sorted(before.keys() | after.keys()):
                    if before.get(key) != after.get(key):
                        print(f"  {key}")
        raise SystemExit(1)
    print("路由、OpenAPI、权限、数据库模型及授权基线一致")


if __name__ == "__main__":
    asyncio.run(main())
