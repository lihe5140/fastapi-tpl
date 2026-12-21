ACTIONS: dict[str, dict[str, tuple[str, ...]]] = {
    "assets": {
        "view": ("查看", "assets.list"),
        "create": ("新增", "assets.create"),
        "detail": ("详情", "assets.detail"),
        "edit": ("编辑", "assets.detail", "assets.update"),
        "status": ("批量启停", "assets.status"),
        "delete": ("删除", "assets.delete"),
        "department": ("分配部门", "system.department.assign"),
        "dictionary": ("读取业务字典", "dict.options", "dict.batch"),
    },
}
