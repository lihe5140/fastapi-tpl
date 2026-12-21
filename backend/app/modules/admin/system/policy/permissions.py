ACTIONS: dict[str, dict[str, tuple[str, ...]]] = {
    "admin.api_resources": {
        "view": ("查看", "system.policy.resources"),
        "roles": ("查看关联角色", "system.policy.resource_roles"),
        "sync": ("同步资源", "system.policy.sync"),
    },
    "admin.policies": {"view": ("查看", "system.policy.list")},
}
