ACTIONS: dict[str, dict[str, tuple[str, ...]]] = {
    "assets": {
        "view": ("查看", "assets.list"),
        "create": ("新增", "assets.create"),
        "dictionary": ("读取业务字典", "dict.options", "dict.batch"),
    },
}
