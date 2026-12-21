# Action name and required API resource codes. Every operation also requires view.
ACTIONS: dict[str, dict[str, tuple[str, ...]]] = {
    "system.accounts": {
        "view": ("查看", "system.account.list"),
        "create": ("新增", "system.account.create", "system.role.options"),
        "edit": ("编辑", "system.account.update"),
        "assign": ("分配角色", "system.role.options"),
        "department": ("分配部门", "system.department.assign"),
        "status": ("启用 / 停用", "system.account.status"),
        "reset": ("重置密码", "system.account.reset_password"),
        "revoke": ("撤销会话", "system.account.revoke_sessions"),
        "delete": ("删除", "system.account.delete"),
    },
}
