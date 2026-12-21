ACTIONS: dict[str, dict[str, tuple[str, ...]]] = {
    "system.menus": {
        "view": ("查看", "system.menu.list", "system.menu.detail"),
        "create": ("新增", "system.menu.create"),
        "edit": ("编辑", "system.menu.update"),
        "delete": ("删除", "system.menu.delete"),
    },
}
