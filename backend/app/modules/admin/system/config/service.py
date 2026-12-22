from fastapi import HTTPException, Request
from pydantic import ValidationError
from sqlalchemy.dialects.mysql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.config import Settings
from app.core.time import china_now
from app.infrastructure.storage.factory import instances
from app.modules.admin.system.account.models import AdminAccount
from app.modules.admin.system.log.service import log_change
from app.modules.shared.config.models import ConfigHistory, ConfigRevision, ConfigValue
from app.modules.shared.config.registry import MAIL, Group
from app.modules.shared.config.schemas import GroupDetail, Revision, SaveGroup
from app.modules.shared.config.service import effective, overrides
from app.modules.shared.log.sanitizer import pick
from app.modules.shared.mail.config import SECRET, prepare


def detail(settings: Settings, group: Group, stored: dict, revision: int) -> GroupDetail:
    fields = group.model.model_json_schema()["properties"]
    if group.code == "upload":
        fields["storage_default"]["enum"] = list(instances(settings))
    locked = group.locked(settings)
    keys = set(group.model.model_fields)
    if group is MAIL:
        keys.add(SECRET)
        if f"mail.{SECRET}" in settings.config_locked_keys:
            locked.add(SECRET)
        fields[SECRET] = {
            "type": "string",
            "widget": "password",
            "title": "授权密码",
            "configured": bool(stored.get(SECRET)),
            "description": "已配置，留空保留原密码"
            if stored.get(SECRET)
            else "未配置，请使用 SMTP 授权密码",
        }
        if not settings.smtp_allowed_endpoints:
            fields["smtp_host"]["description"] = "部署尚未设置 SMTP_ALLOWED_ENDPOINTS"
        if not settings.mail_encryption_key:
            fields[SECRET]["description"] += "。部署尚未设置 MAIL_ENCRYPTION_KEY"
    return GroupDetail(
        code=group.code,
        label=group.label,
        revision=revision,
        fields=fields,
        values=effective(settings, group, stored),
        locked=sorted(locked),
        overridden=sorted((stored.keys() & keys) - locked),
    )


async def save(
    session: AsyncSession,
    request: Request,
    admin: AdminAccount,
    group: Group,
    body: Revision,
) -> GroupDetail:
    settings = request.app.state.settings
    locked = group.locked(settings)
    changes = dict(body.values) if isinstance(body, SaveGroup) else {}
    password = changes.pop(SECRET, "") if group is MAIL else ""
    secret_locked = group is MAIL and f"mail.{SECRET}" in settings.config_locked_keys
    if secret_locked and password:
        raise HTTPException(403, "授权密码由部署环境锁定")
    if changes.keys() & locked:
        raise HTTPException(403, "配置由部署环境锁定")
    if changes.keys() - group.model.model_fields.keys():
        raise HTTPException(422, "包含未注册的配置项")
    # 首次保存时也需串行化。锁定后读取最新覆盖值，避免读取鉴权时建立的旧快照。
    stmt = insert(ConfigRevision).values(group_code=group.code, version=0)
    await session.execute(stmt.on_duplicate_key_update(group_code=stmt.inserted.group_code))
    row = await session.get(ConfigRevision, group.code, with_for_update=True)
    assert row is not None
    if row.version != body.revision:
        raise HTTPException(409, "配置已被其他管理员修改，请重新加载后再保存")
    stored = await overrides(session, group, lock=True)
    before = effective(settings, group, stored)
    defaults = group.defaults(settings)
    reset = not isinstance(body, SaveGroup)
    try:
        after = group.model.model_validate(defaults if reset else before | changes).model_dump()
    except ValidationError as exc:
        field = exc.errors()[0]["loc"][0]
        raise HTTPException(422, f"请检查配置项 {field} 的类型或取值范围") from exc
    if group.code == "upload" and after["storage_default"] not in instances(settings):
        raise HTTPException(422, "存储实例未配置")
    if group.code == "upload" and after["storage_default"] != before["storage_default"]:
        target = instances(settings)[after["storage_default"]]
        if not await run_in_threadpool(target.health_check):
            raise HTTPException(503, "目标存储不可写，未切换默认实例")
    secret_change = False
    if group is MAIL:
        old_token = stored.get(SECRET, "")
        if reset and secret_locked and old_token:
            raise HTTPException(403, "授权密码已锁定，无法重置邮件配置")
        token = prepare(settings, before, after, old_token, password, reset)
        secret_change = token != old_token
        if secret_change:
            # 密文只写入配置表，差异记录仅含状态。
            key = f"mail.{SECRET}"
            credential = await session.get(ConfigValue, key, with_for_update=True)
            if token:
                if credential is None:
                    credential = ConfigValue(config_key=key, group_code=group.code)
                    session.add(credential)
                credential.config_value = stored[SECRET] = token
                credential.updated_by = admin.id
                credential.updated_at = china_now()
            elif credential:
                await session.delete(credential)
                stored.pop(SECRET, None)
            before[SECRET] = "已配置" if old_token else "未配置"
            after[SECRET] = ("已更新" if old_token else "已配置") if token else "已清除"
    names = (stored.keys() & defaults.keys() - locked) if reset else changes.keys()
    changed = sorted(k for k in names if before[k] != after[k] or (reset and k in stored))
    if not changed and not secret_change:
        return detail(settings, group, stored, row.version)
    for name in changed:
        key = f"{group.code}.{name}"
        item = await session.get(ConfigValue, key, with_for_update=True)
        if reset or after[name] == defaults[name]:
            stored.pop(name, None)
            if item:
                await session.delete(item)
        else:
            if item is None:
                item = ConfigValue(config_key=key, group_code=group.code)
                session.add(item)
            item.config_value = stored[name] = after[name]
            item.updated_at = china_now()
            item.updated_by = admin.id
    if secret_change:
        changed.append(SECRET)
    row.version += 1
    op = "reset" if reset else "update"
    session.add(
        ConfigHistory(
            group_code=group.code,
            revision=row.version,
            operation=op,
            before_value={k: before[k] for k in changed},
            after_value={k: after[k] for k in changed},
            operator_id=admin.id,
            operator_name=admin.username,
        )
    )
    safe_fields = {
        k
        for k in changed
        if k
        in {
            "footer_enabled",
            "registration_enabled",
            "admin_creation_enabled",
            "mask_mobile",
            "mask_email",
            "record_body",
            "record_changes",
            "body_limit_kb",
            "changes_limit_kb",
            "login_retention_days",
            "operation_retention_days",
            "enabled",
            "batch_limit",
            "file_max_size_mb",
            "image_max_size_mb",
            "avatar_max_size_mb",
            "formats",
            "image_quality",
            "file_temp_retention_hours",
            "file_recycle_retention_days",
            "login_rate_limit",
            "login_rate_window_seconds",
            "admin_login_max_failures",
            "admin_login_lock_minutes",
        }
    }
    await log_change(
        session,
        request,
        admin,
        module="system_config",
        body=pick(changes, safe_fields) if not reset else None,
        before=pick(before, safe_fields),
        after=pick(after, safe_fields),
        operation=f"config_{op}",
        description=("恢复默认" if reset else "更新") + group.label,
        params={"group": group.code, "revision": row.version, "fields": changed},
    )
    result = detail(settings, group, stored, row.version)
    await session.commit()
    return result
