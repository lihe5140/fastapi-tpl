"""Keep generated clients' component names stable across the package move."""

from typing import Any

from fastapi import FastAPI

# FastAPI qualifies identically named models with their Python module path.
COMPONENT_ALIASES = {
    f"app__modules__{current}__schemas__{name}": f"app__modules__{old}__schemas__{name}"
    for current, old, name in (
        ("shared__files", "files", "Detail"),
        ("admin__user__account", "user_management", "Detail"),
        ("admin__system__auth", "admin_auth", "PasswordChange"),
        ("app__auth", "user_auth", "PasswordChange"),
    )
}


def _references(node: Any, aliases: dict[str, str]) -> None:
    if isinstance(node, list):
        for child in node:
            _references(child, aliases)
    elif isinstance(node, dict):
        if isinstance(node.get("$ref"), str) and node["$ref"] in aliases:
            node["$ref"] = aliases[node["$ref"]]
        for value in node.values():
            _references(value, aliases)


class TemplateAPI(FastAPI):
    def openapi(self) -> dict[str, Any]:
        if self.openapi_schema is not None:
            return self.openapi_schema
        schema = super().openapi()
        models = schema["components"]["schemas"]
        aliases = {}
        for current, original in COMPONENT_ALIASES.items():
            if current in models:
                if original in models:
                    raise ValueError(f"重复的 OpenAPI 模型名 {original}")
                models[original] = models.pop(current)
                aliases[f"#/components/schemas/{current}"] = f"#/components/schemas/{original}"
        _references(schema, aliases)
        return schema
