"""Build isolated enterprise sources. Never edit the developer's checkout."""

import json
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BEFORE_SQUASH = "db3d0343e865f075d63da81d2ddb0c33852c8c46"
OLD = "6739f767aaec1ed4fd3465f9713aa09c57e50679"


def replace(path: Path, before: str, after: str) -> None:
    content = path.read_text()
    if content.count(before) != 1:
        raise ValueError(f"Review extension integration in {path}: {before}")
    path.write_text(content.replace(before, after))


def frontend(target: Path) -> None:
    source = ROOT / "frontend-admin"
    shutil.copytree(
        source,
        target,
        ignore=shutil.ignore_patterns(
            "node_modules", ".umi*", "dist", ".env*", "coverage", "pages-templete", ".git"
        ),
    )
    page = target / "src/pages/equipment"
    page.mkdir()
    shutil.copy(HERE / "index.tsx", page)
    replace(
        target / "config/routes/business.ts",
        "export default [];",
        "import { pageRoute } from './helpers';\nexport default [pageRoute('/equipment')];",
    )


def legacy_checkout(target: Path) -> Path:
    """Keep the retired chain only in the disposable upgrade fixture."""
    target.mkdir()
    archive = target / "release.tar"
    subprocess.run(
        ["git", "archive", "-o", archive, BEFORE_SQUASH, "backend", "examples/enterprise"],
        cwd=ROOT,
        check=True,
    )
    subprocess.run(["tar", "-xf", archive], cwd=target, check=True)
    return target / "backend"


def backend(target: Path, legacy: Path | None = None) -> None:
    if legacy:
        target.mkdir()
        subprocess.run(
            ["git", "archive", "-o", target / "old.tar", OLD, "backend"], cwd=ROOT, check=True
        )
        subprocess.run(["tar", "-xf", "old.tar", "--strip-components=1"], cwd=target, check=True)
    else:
        shutil.copytree(
            ROOT / "backend",
            target,
            ignore=shutil.ignore_patterns(
                ".venv", "var", "static", ".env*", "*.log", "__pycache__", ".*cache", "env"
            ),
        )
        shutil.copytree(ROOT / "backend/static/swagger", target / "static/swagger")
    app = target / "app"
    modules = app / "modules/admin"
    shutil.copytree(
        HERE / "equipment", modules / "equipment", ignore=shutil.ignore_patterns("__pycache__")
    )
    if legacy:
        model = modules / "equipment/models.py"
        replace(model, "import Base, table_name", "import Base")
        replace(model, 'table_name("equipment")', '"equipment"')
    extension = legacy.parent / "examples/enterprise" if legacy else HERE
    shutil.copy(extension / "enterprise_01.py", target / "migrations/versions")
    if not legacy:
        shutil.copy(HERE / "enterprise_merge_assets.py", target / "migrations/versions")
        shutil.copy(HERE / "enterprise_merge_menus.py", target / "migrations/versions")
        shutil.copy(HERE / "enterprise_merge_audit.py", target / "migrations/versions")
        # 仅企业演练副本允许切换历史设备分支。
        rebase = target / "scripts/rebase_dev.py"
        replace(
            rebase,
            'PRE_MANAGEMENT = {"0014_developer", TARGET}',
            'SOURCES = {"enterprise_merge_02", "enterprise_merge_03", '
            '"enterprise_merge_04", "enterprise_merge_05"}\n'
            'PRE_MANAGEMENT = {"enterprise_merge_02", TARGET}',
        )
        replace(rebase, 'TARGET = "0001_initial"', 'TARGET = "enterprise_01"')
    menus = target / "scripts/data/menus.json"
    menus.write_text(
        json.dumps(
            [
                *json.loads(menus.read_text()),
                dict(
                    code="equipment",
                    name="设备台账",
                    path="/equipment",
                    icon="inbox",
                    sort_order=30,
                ),
            ],
            ensure_ascii=False,
        )
    )
    models = app / "database/models.py"
    replace(models, '    "Asset",', '    "Asset",\n    "Equipment",')
    route = app / ("api/v1/router.py" if legacy else "api/v1/admin.py")
    perms = app / (
        "modules/admin_policy/permissions.py" if legacy else "modules/admin/permissions.py"
    )
    for path, statement in [
        (models, "models import Equipment"),
        (route, "router import router as equipment_router"),
        (perms, "permissions import ACTIONS as EQUIPMENT"),
    ]:
        anchor = "from app.modules." + ("asset." if legacy else "admin.assets.")
        replace(path, anchor, f"from app.modules.admin.equipment.{statement}\n{anchor}")
    replace(
        route,
        "router.include_router(asset_router",
        "router.include_router(equipment_router"
        + (', prefix="/api/v1", tags=["设备台账"]' if legacy else ", tags=[ApiTag.EQUIPMENT]")
        + ")\nrouter.include_router(asset_router",
    )
    if legacy:
        replace(perms, "    **ASSETS,", "    **ASSETS,\n    **EQUIPMENT,")
        for before, after in [
            ("admin.system.account", "admin_auth"),
            ("admin.system.policy", "admin_policy"),
            ("admin.system.log", "system_log"),
            ('prefix="/equipment"', 'prefix="/admin/equipment"'),
        ]:
            replace(modules / "equipment/router.py", before, after)
    else:
        tags = app / "api/tags.py"
        replace(tags, "class ApiTag:", 'class ApiTag:\n    EQUIPMENT = "设备台账"')
        replace(
            tags,
            "OPENAPI_TAGS = [",
            'OPENAPI_TAGS = [\n    {"name": ApiTag.EQUIPMENT, '
            '"description": "分页查询设备并按唯一编号登记设备。"},',
        )
        replace(perms, "    ASSETS,", "    ASSETS,\n    EQUIPMENT,")
        tests = target / "tests/test_architecture.py"
        replace(tests, '    "assets",', '    "assets",\n    "equipment",')
        for count, added in [(90, 1), (118, 2), (95, 2)]:
            replace(tests, f", {count})", f", {count + added})")
