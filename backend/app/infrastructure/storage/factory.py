import re

from fastapi import HTTPException

from app.core.config import Settings
from app.infrastructure.storage.base import Storage
from app.infrastructure.storage.local import LocalStorage


def instances(settings: Settings) -> dict[str, Storage]:
    # 云适配器在这里按实例名注册。禁止把未知驱动回退到本地。
    roots = settings.storage_local_instances
    if "local" in roots or any(not re.fullmatch("[a-z][a-z0-9_]{0,63}", k) for k in roots):
        raise ValueError("本地存储实例名无效或占用 local")
    return {k: LocalStorage(v) for k, v in {"local": settings.storage_local_root, **roots}.items()}


def resolve(settings: Settings, name: str, kind: str | None = None) -> Storage:
    driver = instances(settings).get(name)
    if not driver or (kind and driver.kind != kind):
        raise HTTPException(503, "原存储实例未配置或驱动不匹配")
    return driver
