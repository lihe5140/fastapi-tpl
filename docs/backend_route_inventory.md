# 后端路由和权限迁移对照表

配套[后端模块架构调整方案](backend_module_refactor.md)。基线为 Git `6739f76`。从 FastAPI 注册结果、OpenAPI、权限目录和角色动作映射提取，未启动服务或读取现网授权。目标目录已实施，原始模块名保留用于对照。

## 有权限编码的 95 个操作

现有模块相对 `backend/app/modules/`。目标目录相对 `backend/app/modules/admin/`。最后一列列出直接引用该权限的菜单编码和动作键，未展开隐含的查看权限、角色继承或实际授权。授权时仍按原规则补齐依赖。

### `assets/`（6）

| 权限编码 | 方法及完整路径 | 现有模块 | 菜单 / 动作或基础集合 |
| --- | --- | --- | --- |
| `assets.create` | `POST /api/v1/admin/assets` | `asset` | `assets / create` |
| `assets.list` | `GET /api/v1/admin/assets` | `asset` | `assets / view` |
| `assets.detail` | `GET /api/v1/admin/assets/{asset_id}` | `assets` | `assets / detail, edit` |
| `assets.update` | `PUT /api/v1/admin/assets/{asset_id}` | `assets` | `assets / edit` |
| `assets.delete` | `DELETE /api/v1/admin/assets/{asset_id}` | `assets` | `assets / delete` |
| `assets.status` | `POST /api/v1/admin/assets/batch-status` | `assets` | `assets / status` |

### `dict/`（10）

| 权限编码 | 方法及完整路径 | 现有模块 | 菜单 / 动作或基础集合 |
| --- | --- | --- | --- |
| `dict.batch` | `POST /api/v1/admin/dictionaries/batch` | `system_dict` | `assets / dictionary` |
| `dict.item.create` | `POST /api/v1/admin/dict-items` | `system_dict` | `settings.dictionaries / items` |
| `dict.item.delete` | `DELETE /api/v1/admin/dict-items/{item_id}` | `system_dict` | `settings.dictionaries / items` |
| `dict.item.update` | `PATCH /api/v1/admin/dict-items/{item_id}` | `system_dict` | `settings.dictionaries / items` |
| `dict.items` | `GET /api/v1/admin/dict-types/{type_id}/items` | `system_dict` | `settings.dictionaries / view` |
| `dict.options` | `GET /api/v1/admin/dictionaries/{code}` | `system_dict` | `assets / dictionary` |
| `dict.type.create` | `POST /api/v1/admin/dict-types` | `system_dict` | `settings.dictionaries / create` |
| `dict.type.delete` | `DELETE /api/v1/admin/dict-types/{type_id}` | `system_dict` | `settings.dictionaries / delete` |
| `dict.type.update` | `PATCH /api/v1/admin/dict-types/{type_id}` | `system_dict` | `settings.dictionaries / edit` |
| `dict.types` | `GET /api/v1/admin/dict-types` | `system_dict` | `settings.dictionaries / view` |

### `files/`（10）

| 权限编码 | 方法及完整路径 | 现有模块 | 菜单 / 动作或基础集合 |
| --- | --- | --- | --- |
| `files.delete` | `DELETE /api/v1/admin/files/{code}` | `files` | `files.list / delete` |
| `files.detail` | `GET /api/v1/admin/files/{code}/detail` | `files` | `files.list / view` |
| `files.download` | `GET /api/v1/admin/files/{code}/download` | `files` | `files.list / download` |
| `files.limits` | `GET /api/v1/admin/files/limits` | `files` | `files.list / upload` |
| `files.list` | `GET /api/v1/admin/files` | `files` | `files.list / view` |
| `files.preview` | `GET /api/v1/admin/files/{code}/preview` | `files` | `files.list / preview` |
| `files.recycle` | `GET /api/v1/admin/files/recycle` | `files` | `files.recycle / view` |
| `files.references` | `GET /api/v1/admin/files/{code}/references` | `files` | `files.list / view` |
| `files.restore` | `POST /api/v1/admin/files/{code}/restore` | `files` | `files.recycle / restore` |
| `files.upload` | `POST /api/v1/admin/files/upload` | `files` | `files.list / upload` |

### `system/account/`（7）

| 权限编码 | 方法及完整路径 | 现有模块 | 菜单 / 动作或基础集合 |
| --- | --- | --- | --- |
| `system.account.create` | `POST /api/v1/admin/accounts` | `admin_account` | `system.accounts / create` |
| `system.account.delete` | `DELETE /api/v1/admin/accounts/{account_id}` | `admin_account` | `system.accounts / delete` |
| `system.account.list` | `GET /api/v1/admin/accounts` | `admin_account` | `system.accounts / view` |
| `system.account.reset_password` | `POST /api/v1/admin/accounts/{account_id}/reset-password` | `admin_account` | `system.accounts / reset` |
| `system.account.revoke_sessions` | `DELETE /api/v1/admin/accounts/{account_id}/sessions` | `admin_account` | `system.accounts / revoke` |
| `system.account.status` | `PATCH /api/v1/admin/accounts/{account_id}/status` | `admin_account` | `system.accounts / status` |
| `system.account.update` | `PATCH /api/v1/admin/accounts/{account_id}` | `admin_account` | `system.accounts / edit` |

### `system/auth/`（2）

| 权限编码 | 方法及完整路径 | 现有模块 | 菜单 / 动作或基础集合 |
| --- | --- | --- | --- |
| `system.auth.logout` | `POST /api/v1/admin/auth/logout` | `admin_auth` | `BASE_APIS` |
| `system.auth.me` | `GET /api/v1/admin/auth/me` | `admin_auth` | `BASE_APIS` |

### `system/config/`（21）

| 权限编码 | 方法及完整路径 | 现有模块 | 菜单 / 动作或基础集合 |
| --- | --- | --- | --- |
| `system.config.basic.read` | `GET /api/v1/admin/settings/groups/basic` | `system_config` | `settings.parameters / basic_edit`、`settings.parameters / basic_reset`、`settings.parameters / view` |
| `system.config.basic.reset` | `POST /api/v1/admin/settings/groups/basic/reset` | `system_config` | `settings.parameters / basic_reset` |
| `system.config.basic.update` | `PUT /api/v1/admin/settings/groups/basic` | `system_config` | `settings.parameters / basic_edit` |
| `system.config.groups` | `GET /api/v1/admin/settings/groups` | `system_config` | `settings.parameters / view` |
| `system.config.history` | `GET /api/v1/admin/settings/history` | `system_config` | `settings.parameters / history` |
| `system.config.log.read` | `GET /api/v1/admin/settings/groups/log` | `system_config` | `settings.parameters / log_edit`、`settings.parameters / log_read`、`settings.parameters / log_reset` |
| `system.config.log.reset` | `POST /api/v1/admin/settings/groups/log/reset` | `system_config` | `settings.parameters / log_reset` |
| `system.config.log.update` | `PUT /api/v1/admin/settings/groups/log` | `system_config` | `settings.parameters / log_edit` |
| `system.config.mail.read` | `GET /api/v1/admin/settings/groups/mail` | `system_config` | `settings.parameters / mail_edit`、`settings.parameters / mail_read`、`settings.parameters / mail_reset`、`settings.parameters / mail_test` |
| `system.config.mail.reset` | `POST /api/v1/admin/settings/groups/mail/reset` | `system_config` | `settings.parameters / mail_reset` |
| `system.config.mail.test` | `POST /api/v1/admin/settings/mail/test` | `mail` | `settings.parameters / mail_test` |
| `system.config.mail.update` | `PUT /api/v1/admin/settings/groups/mail` | `system_config` | `settings.parameters / mail_edit` |
| `system.config.security.read` | `GET /api/v1/admin/settings/groups/security` | `system_config` | `settings.parameters / security_edit`、`settings.parameters / security_read`、`settings.parameters / security_reset` |
| `system.config.security.reset` | `POST /api/v1/admin/settings/groups/security/reset` | `system_config` | `settings.parameters / security_reset` |
| `system.config.security.update` | `PUT /api/v1/admin/settings/groups/security` | `system_config` | `settings.parameters / security_edit` |
| `system.config.upload.read` | `GET /api/v1/admin/settings/groups/upload` | `system_config` | `settings.parameters / upload_edit`、`settings.parameters / upload_read`、`settings.parameters / upload_reset` |
| `system.config.upload.reset` | `POST /api/v1/admin/settings/groups/upload/reset` | `system_config` | `settings.parameters / upload_reset` |
| `system.config.upload.update` | `PUT /api/v1/admin/settings/groups/upload` | `system_config` | `settings.parameters / upload_edit` |
| `system.config.user.read` | `GET /api/v1/admin/settings/groups/user` | `system_config` | `settings.parameters / user_edit`、`settings.parameters / user_read`、`settings.parameters / user_reset` |
| `system.config.user.reset` | `POST /api/v1/admin/settings/groups/user/reset` | `system_config` | `settings.parameters / user_reset` |
| `system.config.user.update` | `PUT /api/v1/admin/settings/groups/user` | `system_config` | `settings.parameters / user_edit` |

### `system/department/`（7）

| 权限编码 | 方法及完整路径 | 现有模块 | 菜单 / 动作或基础集合 |
| --- | --- | --- | --- |
| `system.department.assign` | `GET /api/v1/admin/department-options` | `admin_department` | `system.accounts / department`、`assets / department` |
| `system.department.create` | `POST /api/v1/admin/departments` | `admin_department` | `system.departments / create` |
| `system.department.delete` | `DELETE /api/v1/admin/departments/{department_id}` | `admin_department` | `system.departments / delete` |
| `system.department.detail` | `GET /api/v1/admin/departments/{department_id}` | `admin_department` | `system.departments / view` |
| `system.department.leaders` | `GET /api/v1/admin/department-leaders` | `admin_department` | `system.departments / create`、`system.departments / edit` |
| `system.department.list` | `GET /api/v1/admin/departments` | `admin_department` | `system.departments / view` |
| `system.department.update` | `PATCH /api/v1/admin/departments/{department_id}` | `admin_department` | `system.departments / edit` |

### `system/log/`（4）

| 权限编码 | 方法及完整路径 | 现有模块 | 菜单 / 动作或基础集合 |
| --- | --- | --- | --- |
| `system.log.login` | `GET /api/v1/admin/logs/login` | `system_log` | `logs.login / view` |
| `system.log.operation` | `GET /api/v1/admin/logs/operation` | `system_log` | `logs.operation / view` |
| `system.log.operation.detail` | `GET /api/v1/admin/logs/operation/{log_id}` | `system/log` | `logs.operation / detail, payload` |
| `system.log.operation.payload` | `GET /api/v1/admin/logs/operation/{log_id}/payload` | `system/log` | `logs.operation / payload` |

### `system/menu/`（5）

| 权限编码 | 方法及完整路径 | 现有模块 | 菜单 / 动作或基础集合 |
| --- | --- | --- | --- |
| `system.menu.create` | `POST /api/v1/admin/menus` | `admin_menu` | `system.menus / create` |
| `system.menu.delete` | `DELETE /api/v1/admin/menus/{menu_id}` | `admin_menu` | `system.menus / delete` |
| `system.menu.detail` | `GET /api/v1/admin/menus/{menu_id}` | `admin_menu` | `system.menus / view` |
| `system.menu.list` | `GET /api/v1/admin/menus` | `admin_menu` | `system.menus / view` |
| `system.menu.update` | `PATCH /api/v1/admin/menus/{menu_id}` | `admin_menu` | `system.menus / edit` |

### `system/policy/`（4）

| 权限编码 | 方法及完整路径 | 现有模块 | 菜单 / 动作或基础集合 |
| --- | --- | --- | --- |
| `system.policy.list` | `GET /api/v1/admin/policies` | `admin_policy` | `developer.policies / view` |
| `system.policy.resource_roles` | `GET /api/v1/admin/policy-resources/{resource_id}/roles` | `admin_policy` | `developer.resources / roles` |
| `system.policy.resources` | `GET /api/v1/admin/policy-resources` | `admin_policy` | `developer.resources / view` |
| `system.policy.sync` | `POST /api/v1/admin/policy-resources/sync` | `admin_policy` | `developer.resources / sync` |

### `system/role/`（7）

| 权限编码 | 方法及完整路径 | 现有模块 | 菜单 / 动作或基础集合 |
| --- | --- | --- | --- |
| `system.role.create` | `POST /api/v1/admin/roles` | `admin_policy` | `system.roles / create` |
| `system.role.delete` | `DELETE /api/v1/admin/roles/{role_id}` | `admin_policy` | `system.roles / delete` |
| `system.role.detail` | `GET /api/v1/admin/roles/{role_id}` | `admin_policy` | `system.roles / view` |
| `system.role.grant` | `GET /api/v1/admin/role-permission-tree` | `admin_policy` | `system.roles / grant` |
| `system.role.list` | `GET /api/v1/admin/roles` | `admin_policy` | `system.roles / view` |
| `system.role.options` | `GET /api/v1/admin/role-options` | `admin_policy` | `system.accounts / assign`、`system.accounts / create` |
| `system.role.update` | `PATCH /api/v1/admin/roles/{role_id}` | `admin_policy` | `system.roles / edit` |

### `user/account/`（12）

| 权限编码 | 方法及完整路径 | 现有模块 | 菜单 / 动作或基础集合 |
| --- | --- | --- | --- |
| `user.account.avatar` | `GET /api/v1/admin/users/{user_id}/avatar/{code}` | `user_management` | `users.accounts / view` |
| `user.account.create` | `POST /api/v1/admin/users` | `user_management` | `users.accounts / create` |
| `user.account.management` | `GET /api/v1/admin/users/{user_id}/management` | `user_management` | `users.accounts / management`、`users.accounts / remark` |
| `user.account.detail` | `GET /api/v1/admin/users/{user_id}` | `user_management` | `users.accounts / contacts`、`users.accounts / detail`、`users.accounts / identities`、`users.accounts / logs` |
| `user.account.identities` | `GET /api/v1/admin/users/{user_id}/identities` | `user_management` | `users.accounts / identities` |
| `user.account.list` | `GET /api/v1/admin/users` | `user_management` | `users.accounts / view` |
| `user.account.logs` | `GET /api/v1/admin/users/{user_id}/login-logs` | `user_management` | `users.accounts / logs` |
| `user.account.reset` | `POST /api/v1/admin/users/{user_id}/reset-password` | `user_management` | `users.accounts / reset` |
| `user.account.revoke` | `DELETE /api/v1/admin/users/{user_id}/sessions` | `user_management` | `users.accounts / revoke` |
| `user.account.status` | `PATCH /api/v1/admin/users/{user_id}/status` | `user_management` | `users.accounts / status` |
| `user.account.remark` | `PATCH /api/v1/admin/users/{user_id}/remark` | `user_management` | `users.accounts / remark` |
| `user.account.view_sensitive` | `GET /api/v1/admin/users/{user_id}/contacts` | `user_management` | `users.accounts / contacts` |

## 其余 23 个操作

没有直接声明 AdminPermission 的操作仍需保留原有身份、刷新凭证、强制改密、注册开关和限流条件。下表仅标出主要入口约束。目标路径相对 `backend/app/`。

| 方法及完整路径 | 主要入口约束 | 目标归属 |
| --- | --- | --- |
| `DELETE /api/v1/admin/auth/avatar` | 管理员 JWT | `modules/admin/system/auth/` |
| `POST /api/v1/admin/auth/avatar` | 管理员 JWT | `modules/admin/system/auth/` |
| `GET /api/v1/admin/auth/avatar/{filename}` | 管理员 JWT | `modules/admin/system/auth/` |
| `POST /api/v1/admin/auth/login` | 登录凭据 | `modules/admin/system/auth/` |
| `POST /api/v1/admin/auth/password` | 管理员 JWT | `modules/admin/system/auth/` |
| `GET /api/v1/admin/auth/profile` | 管理员 JWT | `modules/admin/system/auth/` |
| `PATCH /api/v1/admin/auth/profile` | 管理员 JWT | `modules/admin/system/auth/` |
| `POST /api/v1/admin/auth/refresh` | 刷新令牌 | `modules/admin/system/auth/` |
| `GET /api/v1/admin/menus/current` | 管理员 JWT | `modules/admin/system/menu/` |
| `POST /api/v1/app/auth/login` | 登录凭据 | `modules/app/auth/` |
| `POST /api/v1/app/auth/logout` | 客户端 JWT，允许临时密码阶段 | `modules/app/auth/` |
| `GET /api/v1/app/auth/me` | 客户端 JWT，允许临时密码阶段 | `modules/app/auth/` |
| `POST /api/v1/app/auth/password` | 客户端 JWT，允许临时密码阶段 | `modules/app/auth/` |
| `POST /api/v1/app/auth/refresh` | 刷新令牌 | `modules/app/auth/` |
| `POST /api/v1/app/auth/register` | 公开注册开关 | `modules/app/auth/` |
| `GET /api/v1/app/profile` | 客户端 JWT，需完成改密 | `modules/app/auth/` |
| `PATCH /api/v1/app/profile` | 客户端 JWT，需完成改密 | `modules/app/auth/` |
| `DELETE /api/v1/app/profile/avatar` | 客户端 JWT，需完成改密 | `modules/app/auth/` |
| `POST /api/v1/app/profile/avatar` | 客户端 JWT，需完成改密 | `modules/app/auth/` |
| `GET /api/v1/app/profile/avatar/{code}` | 客户端 JWT，需完成改密 | `modules/app/auth/` |
| `GET /api/v1/public/settings` | 公开字段白名单 | `api/v1/public.py` |
| `GET /health/live` | 存活探针 | `api/v1/health.py` |
| `GET /health/ready` | 就绪探针 | `api/v1/health.py` |
