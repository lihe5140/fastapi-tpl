# 客户端用户管理

后台入口为「用户管理 → 客户端用户」，路由为 `/users/accounts`。客户端账号和管理员账号各自独立。客户端用户不分配管理角色和部门。本次交付包括后台页面和客户端 API，独立客户端需接入改密和用户名修改流程。

## 注册与后台新增

进入「系统配置 → 参数设置 → 用户注册」。两个开关独立生效，读取配置、修改配置和新增用户分别授权。

| 开放客户端注册 | 允许后台新增客户端用户 | 可用入口 |
| --- | --- | --- |
| 关闭 | 关闭 | 暂停新开户，已有用户仍可登录 |
| 开启 | 关闭 | 仅客户端自主注册，建议常规运营使用 |
| 关闭 | 开启 | 仅授权管理员代建 |
| 开启 | 开启 | 两个入口均可用 |

后台开关 `user.admin_creation_enabled` 默认为关闭，可用 `CONFIG_LOCKED_KEYS` 锁定。开启后为角色授予「客户端用户 → 新增」，重新进入或刷新列表后可见按钮。列表返回 `admin_creation_enabled`，后台提交时重新读取配置。关闭时即使是超级管理员也无法代建，接口返回 403。客户端 `POST /api/v1/app/auth/register` 只检查自主注册开关。

后台新增必填 `identity_type`、`identifier` 和 `password`，支持手机号或邮箱以及 12 至 256 位临时密码。新账号启用，返回用户 ID，首次登录必须改密。昵称、性别、头像、生日和签名由用户自己维护。后台无通用编辑和删除入口。

## 客户端用户名

自主注册和后台新增时均无需填写 `username`，服务端生成 `user_` 加随机字符串。已有用户[升级时自动补齐](deployment_and_upgrade.md#客户端用户名升级)。用户名与昵称独立，登录仍使用手机号或邮箱。`GET /api/v1/app/auth/me` 返回用户名，后台仅可查看和搜索。

1. 客户端个人中心调用 `GET /api/v1/app/profile`，仅在 `can_change_username` 为 true 时开放修改入口，提交前提示用户只能修改一次。
2. 调用 `PATCH /api/v1/app/profile`，请求示例为 `{"username":"new_name"}`。去除首尾空白后须为 1 至 64 个可打印字符。省略表示不修改，显式传 null、空白或非法值返回 422。
3. 修改成功后使用响应中的 `username` 和 `can_change_username: false` 更新界面。再次改名返回 409（`USERNAME_CHANGE_LIMIT`）。用户名按数据库排序规则判重，占用时返回 409（`USERNAME_TAKEN`）。提交原值、保存失败、修改昵称或头像均不消耗改名机会。

## 后台操作

- 用户列表支持用户 ID、用户名或昵称关键词、完整手机号或邮箱、登录方式、状态、注册时间及最后登录时间筛选。时间按中国时间填写。手机号和邮箱只作精确匹配，避免在代理访问日志中保留查询串。
- 详情默认脱敏，按权限显示登录身份、登录记录和管理信息。查看完整联系方式记录审计。管理信息和用户资料独立授权。只获管理信息权限时，详情仅显示管理信息。
- 备注仅限内部管理。授权后列表返回 `remark`，编辑备注同时授予查看管理信息。最多 500 字，传 null 或空白可清除。客户端无法读取或写入。首次备注或状态操作才创建管理记录。
- 停用须传 `{"status":"disabled","reason":"异常登录"}`，原因最多 255 字。停用时间、操作管理员 ID 和原因仅对管理信息查看者可见。启用传 `{"status":"active"}` 并清空当前停用信息，保留管理备注。重复提交相同状态返回 409。
- 停用、强制退出登录、重置密码及本人改密均使旧会话失效。重新启用需再次登录。重置密码经二次确认后设置临时密码，影响全部本地手机号和邮箱身份。单独审批完整联系方式、强制退出及重置密码权限。
- 管理操作的请求摘要仅记录目标用户 ID，不保留备注和停用原因正文。后台新增用户时按[日志配置](system_config.md#在操作日志中查看联系方式)记录该次提交的手机号或邮箱。查看明文需同时具备查看载荷与变更、完整联系方式权限。

| 管理接口（前缀 `/api/v1/admin/users`） | 权限后缀（前缀 `user.account.`） |
| --- | --- |
| GET 根路径、GET /{user_id}/avatar/{code} | list、avatar |
| GET /{user_id} | detail |
| GET /{user_id}/identities | identities |
| GET /{user_id}/contacts | view_sensitive |
| GET /{user_id}/login-logs | logs |
| POST 根路径 | create |
| GET /{user_id}/management | management |
| PATCH /{user_id}/remark | remark |
| PATCH /{user_id}/status | status |
| POST /{user_id}/reset-password | reset |
| DELETE /{user_id}/sessions | revoke |

## 客户端接入

所有路径相对 `/api/v1/app`。使用客户端自己的 Bearer 令牌。

1. 注册或登录成功后检查 `must_change_password`。也可通过 `GET /auth/me` 查询。为 true 时仅允许查询本人账号、修改密码和退出，刷新和资料接口返回 403。
2. 调用 `POST /auth/password`，提交 `current_password` 和 `new_password`。新密码至少 12 位，不能与当前密码相同。成功返回 204，清除本地令牌并重新登录。主动改密流程相同。
3. `PATCH /profile` 只传昵称、性别、生日、签名等资料字段。旧头像字符串仍可读取，写入时必须省略 avatar。上传头像使用 `POST /profile/avatar`，表单为 multipart/form-data，字段名为 file。恢复默认头像使用 `DELETE /profile/avatar`。读取新头像需要携带本人令牌请求返回的站内地址。
4. 头像原图上限为 2 MiB，同时受上传配置中更小的限制及格式白名单约束。保存失败时资料及文件引用随事务回滚。

## 升级与回退

按[客户端用户管理升级说明](deployment_and_upgrade.md#客户端用户管理升级)迁移和同步权限。旧后台的资料编辑及删除调用必须移除，新增时不再接受资料、头像或状态。原有用户、已软删除记录和身份绑定保持原样。
