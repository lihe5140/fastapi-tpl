ACTIONS: dict[str, dict[str, tuple[str, ...]]] = {
    "logs.login": {"view": ("查看", "system.log.login")},
    "logs.operation": {
        "view": ("查看", "system.log.operation"),
        "detail": ("查看详情", "system.log.operation.detail"),
        "payload": (
            "查看载荷与变更",
            "system.log.operation.detail",
            "system.log.operation.payload",
        ),
    },
}
