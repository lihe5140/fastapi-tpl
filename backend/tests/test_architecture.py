"""Package boundaries and route ownership are checked off-line, without a lifespan."""

import ast
from importlib.util import resolve_name
from pathlib import Path
from unittest import TestCase

from fastapi.routing import iter_route_contexts

from app.core.config import get_settings
from app.main import app
from app.modules.admin.permissions import ACTIONS, BASE_APIS
from app.modules.shared.config.public import PUBLIC_FIELDS

# Longest matching business prefix, independent of the menu using the permission.
PREFIXES = {
    "system.auth",
    "system.account",
    "system.department",
    "system.menu",
    "system.role",
    "system.policy",
    "system.config",
    "system.log",
    "user.account",
    "dict",
    "assets",
    "files",
}
ROOT = Path(__file__).resolve().parents[1]


def imports(file: Path):
    package = ".".join(file.parent.relative_to(ROOT).parts)
    for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            for item in node.names:
                yield item.name
        elif isinstance(node, ast.ImportFrom):
            base = resolve_name("." * node.level + (node.module or ""), package)
            for item in node.names:
                yield f"{base}.{item.name}"


class ArchitectureTests(TestCase):
    def test_boundaries(self):
        allowed = {"admin": {"admin", "shared"}, "app": {"app", "shared"}, "shared": {"shared"}}
        for folder, targets in (
            ("core", set()),
            ("api/v1/public.py", {"shared"}),
            *((f"modules/{key}", values) for key, values in allowed.items()),
        ):
            source = ROOT / "app" / folder
            for file in [source] if source.is_file() else source.rglob("*.py"):
                for module in imports(file):
                    if module.startswith("app.modules."):
                        self.assertIn(module.split(".")[2], targets, f"{file} → {module}")
                    if folder != "api/v1/public.py":
                        self.assertFalse(module.startswith("app.api."), f"{file} → {module}")

    def test_ownership(self):
        resources = app.state.permission_resources
        routes = {}
        for route in iter_route_contexts(app.routes):
            if not hasattr(route, "dependant"):
                continue
            for method in route.methods:
                key = method, route.path_format
                self.assertNotIn(key, routes)
                routes[key] = route.endpoint.__module__
        for code, resource in resources.items():
            prefixes = [prefix for prefix in PREFIXES if code.startswith(prefix + ".")]
            self.assertTrue(prefixes, code)
            prefix = max(prefixes, key=len)
            self.assertTrue(resource.path.startswith("/api/v1/admin/"), code)
            module = routes.pop((resource.method, resource.path))
            self.assertTrue(module.startswith(f"app.modules.admin.{prefix}."), f"{module} → {code}")
            self.assertEqual(resource.module, code.split(".")[0])
        # Every new unprotected admin route needs explicit review.
        admin_exceptions = {
            ("POST", "auth/login"),
            ("POST", "auth/refresh"),
            ("POST", "auth/password"),
            ("GET", "auth/profile"),
            ("PATCH", "auth/profile"),
            ("GET", "auth/avatar/{filename}"),
            ("POST", "auth/avatar"),
            ("DELETE", "auth/avatar"),
            ("GET", "menus/current"),
        }
        self.assertEqual(
            {
                (m, p.removeprefix("/api/v1/admin/"))
                for m, p in routes
                if p.startswith("/api/v1/admin/")
            },
            admin_exceptions,
        )
        used = {code for menu in ACTIONS.values() for _, *codes in menu.values() for code in codes}
        self.assertEqual(used | BASE_APIS, set(resources))

    def test_startup_mode(self):
        for env, mode, expected in (
            ("dev", "auto", False),
            ("dev", "check", True),
            ("prod", "auto", True),
            ("test", "check", True),
        ):
            settings = get_settings().model_copy(
                update={"environment": env, "permission_resource_sync_mode": mode}
            )
            self.assertEqual(settings.check_resources_on_startup, expected)

    def test_operation_descriptions(self):
        for path, operations in app.openapi()["paths"].items():
            for method, operation in operations.items():
                if not isinstance(operation, dict) or "responses" not in operation:
                    continue
                with self.subTest(path=path, method=method):
                    description = operation.get("description", "").strip()
                    self.assertRegex(description, r"[一-鿿]", "请补充中文接口说明")
                    self.assertNotEqual(description, operation.get("summary", "").strip())

    def test_public_contract(self):
        schema = app.openapi()
        self.assertEqual(
            PUBLIC_FIELDS,
            {
                "system_name",
                "login_title",
                "login_description",
                "footer_enabled",
                "copyright",
                "icp_number",
                "police_number",
            },
        )
        self.assertEqual(set(schema["components"]["schemas"]["Basic"]["properties"]), PUBLIC_FIELDS)
        self.assertEqual(len(schema["paths"]), 88)
        self.assertEqual(sum(map(len, schema["paths"].values())), 116)
        self.assertEqual(len(app.state.permission_resources), 93)
