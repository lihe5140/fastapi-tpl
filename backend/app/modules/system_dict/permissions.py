ACTIONS: dict[str, dict[str, tuple[str, ...]]] = {
    "settings.dictionaries": {
        "view": ("查看", "dict.types", "dict.items"),
        "create": ("新增字典", "dict.type.create"),
        "edit": ("编辑字典", "dict.type.update"),
        "delete": ("删除字典", "dict.type.delete"),
        "items": ("维护字典项", "dict.item.create", "dict.item.update", "dict.item.delete"),
    }
}
