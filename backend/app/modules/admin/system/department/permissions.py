ACTIONS: dict[str, dict[str, tuple[str, ...]]] = {
    "system.departments": {
        "view": ("查看", "system.department.list", "system.department.detail"),
        "create": ("新增", "system.department.create", "system.department.leaders"),
        "edit": ("编辑", "system.department.update", "system.department.leaders"),
        "delete": ("删除", "system.department.delete"),
    }
}
