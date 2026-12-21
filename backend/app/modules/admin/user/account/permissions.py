ACTIONS: dict[str, dict[str, tuple[str, ...]]] = {
    "users.accounts": {
        "view": ("查看", "user.account.list", "user.account.avatar"),
        "detail": ("详情", "user.account.detail"),
        "contacts": ("完整联系方式", "user.account.detail", "user.account.view_sensitive"),
        "identities": ("登录身份", "user.account.detail", "user.account.identities"),
        "logs": ("登录记录", "user.account.detail", "user.account.logs"),
        "create": ("新增", "user.account.create"),
        "edit": ("编辑", "user.account.detail", "user.account.update"),
        "status": ("启停", "user.account.status"),
        "reset": ("重置密码", "user.account.reset"),
        "revoke": ("撤销会话", "user.account.revoke"),
        "delete": ("删除", "user.account.delete"),
    }
}
