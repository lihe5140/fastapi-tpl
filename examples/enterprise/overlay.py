"""Build isolated enterprise sources. Never edit the developer's checkout."""

import json
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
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


def backend(target: Path, legacy: bool = False) -> None:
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
    shutil.copy(HERE / "enterprise_01.py", target / "migrations/versions")
    if not legacy:
        for merge in HERE.glob("enterprise_merge_*.py"):
            shutil.copy(merge, target / "migrations/versions")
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
        + (', prefix="/api/v1"' if legacy else "")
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
        replace(perms, "    ASSETS,", "    ASSETS,\n    EQUIPMENT,")
        tests = target / "tests/test_architecture.py"
        replace(tests, '    "assets",', '    "assets",\n    "equipment",')
        for count, added in [(84, 1), (112, 2), (89, 2)]:
            replace(tests, f", {count})", f", {count + added})")
