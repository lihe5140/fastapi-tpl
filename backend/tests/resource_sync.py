"""Exercise resource retirement in a disposable install, rolling back all changes."""

import asyncio
from dataclasses import replace

from sqlalchemy import select

from app.core.config import get_settings
from app.database.session import SessionFactory, engine
from app.main import app
from app.modules.admin.system.policy.models import AdminApiResource, CasbinRule, PolicyRevision
from app.modules.admin.system.policy.resources import (
    PermissionResource,
    keymatch_path,
    sync_resources,
)


async def main() -> None:
    assert get_settings().database_name.startswith("tpl_check_")
    async with SessionFactory() as session:
        catalog = app.state.permission_resources.copy()
        path = "/api/v1/admin/test-sync"
        for method in ("GET", "POST"):
            code = f"test.{method.lower()}"
            catalog[code] = PermissionResource(code, "测试", "test", method, path, code, "")
        await sync_resources(session, catalog)
        # Reusing an existing method/path under a new code must fail before writing.
        conflict = catalog.copy()
        conflict["test.other"] = replace(conflict.pop("test.get"), code="test.other")
        details: list[str] = []
        await sync_resources(session, conflict, check_only=True, differences=details)
        assert any("冲突" in line for line in details)
        try:
            await sync_resources(session, conflict)
        except ValueError:
            pass
        else:
            raise AssertionError("Expected a route collision")
        assert not session.dirty and not session.new
        # Even a path parameter rename can retire a keyMatch2 grant.
        original = next(r for r in catalog.values() if "{account_id}" in r.path)
        session.add(
            CasbinRule(
                ptype="p", v0="rename_probe", v1=keymatch_path(original.path), v2=original.method
            )
        )
        await session.flush()
        for altered in (
            replace(original, path=original.path.replace("{account_id}", "{id}")),
            replace(original, method="HEAD"),
        ):
            details = []
            preview = await sync_resources(
                session, {**catalog, original.code: altered}, check_only=True, differences=details
            )
            assert preview.updated == 1 and preview.revoked >= 1
            assert any("rename_probe" in line for line in details)
            assert not session.dirty and not session.deleted
        catalog.pop("test.get")
        catalog["test.post"] = replace(catalog["test.post"], path=path + "/new")
        for action in ("GET", "POST", "MENU"):
            session.add(CasbinRule(ptype="p", v0="test_sync", v1=path, v2=action))
        await session.flush()
        revision = await session.get(PolicyRevision, 1)
        version = revision.version
        preview = await sync_resources(session, catalog, check_only=True)
        assert preview.retired == preview.updated == 1 and not session.dirty
        assert preview.revoked == 2 and revision.version == version and not session.deleted
        assert not session.new and not session.dirty
        result = await sync_resources(session, catalog)
        assert preview == result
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
        changes: list[str] = []
        catalog["test.get"] = PermissionResource(
            "test.get", "测试", "test", "GET", path, "test.get", ""
        )
        restored = await sync_resources(session, catalog, check_only=True, differences=changes)
        assert restored.updated == 1 and any("重新激活" in line for line in changes)
        assert not session.dirty
        await session.rollback()
    await engine.dispose()
    print("Resource retirement, revision and repeat sync passed.")


if __name__ == "__main__":
    asyncio.run(main())
