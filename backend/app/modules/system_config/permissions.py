from app.modules.system_config.registry import GROUPS

PARAMETERS: dict[str, tuple[str, ...]] = {
    "view": ("查看", "system.config.groups", "system.config.basic.read"),
}
for group in GROUPS:
    prefix = f"system.config.{group.code}"
    if group.code != "basic":
        PARAMETERS[f"{group.code}_read"] = (f"查看{group.label}", f"{prefix}.read")
    PARAMETERS[f"{group.code}_edit"] = (
        f"修改{group.label}",
        f"{prefix}.read",
        f"{prefix}.update",
    )
    PARAMETERS[f"{group.code}_reset"] = (
        f"恢复默认{group.label}",
        f"{prefix}.read",
        f"{prefix}.reset",
    )
PARAMETERS["mail_test"] = ("发送测试邮件", "system.config.mail.read", "system.config.mail.test")
PARAMETERS["history"] = ("查看变更记录", "system.config.history")
ACTIONS = {"settings.parameters": PARAMETERS}
