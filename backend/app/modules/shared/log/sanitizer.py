"""仅接收业务层显式选取的数据，不读取原始 HTTP 请求。"""

import json
import re
from typing import Any

from pydantic import BaseModel

IDENTIFIERS = (
    "id",
    "account_id",
    "user_id",
    "role_id",
    "department_id",
    "menu_id",
    "role_code",
    "code",
    "group",
)
SUMMARY = {
    *IDENTIFIERS,
    "ids",
    "revision",
    "type",
    "menu_type",
    "status",
    "fields",
    "created",
    "updated",
    "retired",
    "revoked",
    "unchanged",
    "total",
}
PRIVATE = re.compile(
    r"pass(word|wd)?|pwd|secret|token|cookie|authorization|credential|api[_-]?key|access[_-]?key|private[_-]?key|signature|captcha|otp|external_url|remark|bio|real_name",
    re.I,
)
TRUNCATED = {"_truncated": True}


def pick(source: Any, fields: set[str]) -> dict:
    if isinstance(source, BaseModel):
        return source.model_dump(mode="json", include=fields, exclude_unset=True)
    if isinstance(source, dict):
        return {k: v for k, v in source.items() if k in fields}
    return {k: getattr(source, k) for k in fields if hasattr(source, k)}


def mask_middle(value: str) -> str:
    """保留两端，短账号尽量保留可辨识的字符。"""
    if len(value) <= 1 or value == "****":
        return "****"
    if len(value) <= 4:
        return value[0] + "****" + (value[-1] if len(value) > 2 else "")
    start = max(1, (len(value) - 4) // 2)
    return value[:start] + "****" + value[start + 4 :]


def contact(value: str, config: dict, kind: str = "") -> str:
    if not value:
        return value
    local, sep, domain = value.rpartition("@")
    if sep or kind == "email":
        if config.get("mask_email", True):
            return mask_middle(local) + "@" + domain if sep else mask_middle(value)
    elif (kind == "mobile" or re.fullmatch(r"\+?[0-9]{7,15}", value)) and config.get(
        "mask_mobile", True
    ):
        prefix = "+" if value.startswith("+") else ""
        return prefix + mask_middle(value.removeprefix("+"))
    return value


def operation_identity(username: str, description: str | None, config: dict) -> dict:
    # 管理员账号可以是手机号或邮箱，历史说明中也可能包含操作目标账号。
    if description:
        description = re.sub(r"\S+", lambda m: contact(m.group(), config), description)
    return {
        "username": contact(username.strip(), config)[:64],
        "description": description[:255] if description else description,
    }


def clean(value: Any, config: dict, depth: int = 0, key: str = "") -> Any:
    if PRIVATE.search(key):
        return "***"
    if isinstance(value, (list, dict)):
        if depth >= 5:
            return TRUNCATED
        if isinstance(value, list):
            kept = value if len(value) <= 100 else value[:99] + [TRUNCATED]
            return [clean(v, config, depth + 1, key) for v in kept]
        return {k: clean(v, config, depth + 1, k) for k, v in value.items()}
    if isinstance(value, str):
        if "email" in key.lower():
            value = contact(value, config, "email")
        elif re.search("mobile|phone", key, re.I):
            value = contact(value, config, "mobile")
        return value if len(value) <= 1000 else value[:999] + "…"
    return value if value is None or isinstance(value, (int, bool, float)) else None


def bounded(data: dict, limit: int, config: dict | None = None) -> dict | None:
    if not data:
        return None
    safe = clean(data, config or {})
    if len(json.dumps(safe, ensure_ascii=False).encode()) > limit:
        return TRUNCATED
    return safe


def summary(params: dict | None) -> dict | None:
    # 旧版本曾把表单展开到摘要，读取历史记录也必须执行同一白名单。
    if not isinstance(params, dict):
        return None
    data: dict[str, Any] = {
        k: v for k, v in params.items() if k in SUMMARY and isinstance(v, (str, int))
    }
    if isinstance(params.get("ids"), list):
        data["ids"] = [v for v in params["ids"] if isinstance(v, int)]
    if isinstance(params.get("fields"), list):
        data["fields"] = [
            k
            for k in params["fields"]
            if isinstance(k, str) and re.fullmatch("[a-z_]{1,64}", k) and not PRIVATE.search(k)
        ]
    return bounded(data, 4096)


def payload(
    config: dict, body: dict | None, before: dict | None, after: dict | None
) -> tuple[dict | None, dict | None]:
    request_body = (
        bounded(body or {}, min(16, config["body_limit_kb"]) * 1024, config)
        if config["record_body"]
        else None
    )
    if not config["record_changes"]:
        return request_body, None
    old, new = before or {}, after or {}
    keys = {k for k in old.keys() | new.keys() if old.get(k) != new.get(k)}
    changes = {"before": pick(old, keys), "after": pick(new, keys)} if keys else {}
    return request_body, bounded(changes, min(32, config["changes_limit_kb"]) * 1024, config)
