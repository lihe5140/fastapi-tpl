ACTIONS: dict[str, dict[str, tuple[str, ...]]] = {
    "files.list": {
        "view": ("查看本人文件", "files.list", "files.detail", "files.references"),
        "upload": ("上传", "files.upload", "files.limits"),
        "preview": ("预览", "files.preview"),
        "download": ("下载", "files.download"),
        "delete": ("移入回收站", "files.delete"),
    },
    "files.recycle": {
        "view": ("查看本人回收站", "files.recycle"),
        "restore": ("恢复", "files.restore"),
    },
}
