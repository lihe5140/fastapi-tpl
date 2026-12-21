ACTIONS: dict[str, dict[str, tuple[str, ...]]] = {
    "system.roles": {
        "view": ("查看", "system.role.list", "system.role.detail"),
        "create": ("新增", "system.role.create"),
        "edit": ("编辑", "system.role.update"),
        "grant": ("配置权限", "system.role.grant"),
        "delete": ("删除", "system.role.delete"),
    },
}
