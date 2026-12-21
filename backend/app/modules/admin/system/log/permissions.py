ACTIONS: dict[str, dict[str, tuple[str, ...]]] = {
    "admin.logs.login": {"view": ("查看", "system.log.login")},
    "admin.logs.operation": {"view": ("查看", "system.log.operation")},
}
