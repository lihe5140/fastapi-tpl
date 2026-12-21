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
        models["ApiError"] = {
            "type": "object",
            "required": ["code", "message", "request_id", "detail"],
            "properties": {
                "code": {"type": "string", "description": "稳定错误码"},
                "message": {"type": "string", "description": "错误提示"},
                "request_id": {"type": "string", "description": "请求追踪 ID"},
                "detail": {"description": "兼容旧客户端的错误详情或校验错误列表"},
            },
        }
        error = {
            "description": "请求失败",
            "content": {"application/json": {"schema": {"$ref": "#/components/schemas/ApiError"}}},
        }
        for path, methods in schema["paths"].items():
            if not path.startswith("/api/v1/"):
                continue
            for operation in methods.values():
                if not isinstance(operation, dict) or "responses" not in operation:
                    continue
                responses = operation["responses"]
                responses.setdefault("default", error)
                if responses.get("422", {}).get("description") == "Validation Error":
                    responses["422"] = error
        return schema
