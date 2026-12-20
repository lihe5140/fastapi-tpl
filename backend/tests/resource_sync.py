"""Exercise resource retirement in a disposable install, rolling back all changes."""

import asyncio
from dataclasses import replace

from sqlalchemy import select

from app.core.config import get_settings
from app.database.session import SessionFactory, engine
from app.main import app
from app.modules.admin_policy.models import AdminApiResource, CasbinRule, PolicyRevision
from app.modules.admin_policy.resources import PermissionResource, sync_resources


async def main() -> None:
    assert get_settings().database_name.startswith("tpl_check_")
    async with SessionFactory() as session:
        catalog = app.state.permission_resources.copy()
        path = "/api/v1/admin/test-sync"
        for method in ("GET", "POST"):
            code = f"test.{method.lower()}"
            catalog[code] = PermissionResource(code, "测试", "test", method, path, code, "")
        await sync_resources(session, catalog)
        catalog.pop("test.get")
        catalog["test.post"] = replace(catalog["test.post"], path=path + "/new")
        for action in ("GET", "POST", "MENU"):
            session.add(CasbinRule(ptype="p", v0="test_sync", v1=path, v2=action))
        await session.flush()
        revision = await session.get(PolicyRevision, 1)
        version = revision.version
        preview = await sync_resources(session, catalog, check_only=True)
        assert preview.retired == preview.updated == 1 and not session.dirty
        result = await sync_resources(session, catalog)
        assert result.revoked == 2 and revision.version == version + 1
        assert (
            await session.scalar(
                select(AdminApiResource.status).where(AdminApiResource.code == "test.get")
            )
            == "inactive"
        )
        remaining = await session.scalars(select(CasbinRule.v2).where(CasbinRule.v0 == "test_sync"))
        assert remaining.all() == ["MENU"]
        assert not any((await sync_resources(session, catalog)).model_dump().values())
        await session.rollback()
    await engine.dispose()
    print("Resource retirement, revision and repeat sync passed.")


if __name__ == "__main__":
    asyncio.run(main())
