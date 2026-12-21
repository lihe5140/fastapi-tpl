ACTIONS: dict[str, dict[str, tuple[str, ...]]] = {
    "users.accounts": {
        "view": ("查看", "user.account.list", "user.account.avatar"),
        "detail": ("详情", "user.account.detail"),
        "contacts": ("完整联系方式", "user.account.detail", "user.account.view_sensitive"),
        "identities": ("登录身份", "user.account.detail", "user.account.identities"),
        "logs": ("登录记录", "user.account.detail", "user.account.logs"),
        "create": ("新增", "user.account.create"),
        "management": ("查看管理信息", "user.account.management"),
        "remark": ("编辑备注", "user.account.management", "user.account.remark"),
        "status": ("启停", "user.account.status"),
        "reset": ("重置密码", "user.account.reset"),
        "revoke": ("强制退出登录", "user.account.revoke"),
    }
}
