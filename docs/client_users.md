# 客户端用户管理

后台入口为「用户管理 → 客户端用户」，路由为 `/users/accounts`。客户端账号和管理员账号各自独立。客户端用户不分配管理角色和部门。本次交付包括后台页面和客户端 API，独立客户端需自行接入改密流程。

## 后台操作

- 列表支持按用户 ID、关键词（昵称、手机号或邮箱）、登录方式、状态、注册时间和最后登录时间筛选。时间按中国时间填写。多身份账号在列表只占一行。
- 新增时选择手机号或邮箱，设置至少 12 位的临时密码，可同时设置资料和启用状态。系统配置中的注册开关只控制公开注册。后台新增只返回用户 ID。
- 详情的默认联系方式和登录身份均脱敏。查看完整联系方式会记录操作者和目标用户 ID。登录记录仅包含当前客户端用户的事件。
- 编辑可修改昵称、头像、性别、生日和签名。手机号和邮箱只读。重置密码影响该账号所有本地手机号和邮箱登录身份。
- 停用、重置密码、撤销全部会话、用户本人改密和删除都会撤销刷新令牌并递增会话版本。重新启用后需重新登录。软删除保留登录身份、头像引用和业务历史，原手机号或邮箱不能立即复用。

在「角色管理」中给普通角色勾选「客户端用户」及所需操作。建议单独审批完整联系方式、重置密码和删除权限。仅查看列表时，仍可按手机号和邮箱搜索。避免在代理访问日志中保留查询串。

| 管理接口（前缀 `/api/v1/admin/users`） | 权限后缀（前缀 `user.account.`） |
| --- | --- |
| GET 根路径、GET /{user_id}/avatar/{code} | list、avatar |
| GET /{user_id} | detail |
| GET /{user_id}/identities | identities |
| GET /{user_id}/contacts | view_sensitive |
| GET /{user_id}/login-logs | logs |
| POST 根路径、PATCH /{user_id} | create、update |
| PATCH /{user_id}/status | status |
| POST /{user_id}/reset-password | reset |
| DELETE /{user_id}/sessions、DELETE /{user_id} | revoke、delete |

## 客户端接入

所有路径相对 `/api/v1/app`。使用客户端自己的 Bearer 令牌。

1. 注册或登录成功后检查 `must_change_password`。也可通过 `GET /auth/me` 查询。为 true 时仅允许查询本人账号、修改密码和退出，刷新和资料接口返回 403。
2. 调用 `POST /auth/password`，提交 `current_password` 和 `new_password`。新密码至少 12 位，不能与当前密码相同。成功返回 204，清除本地令牌并重新登录。主动改密流程相同。
3. `PATCH /profile` 只传昵称、性别、生日、签名等资料字段。旧头像字符串仍可读取，写入时必须省略 avatar。上传头像使用 `POST /profile/avatar`，表单为 multipart/form-data，字段名为 file。恢复默认头像使用 `DELETE /profile/avatar`。读取新头像需要携带本人令牌请求返回的站内地址。
4. 头像原图上限为 2 MiB，同时受上传配置中更小的限制及格式白名单约束。后台新增和编辑在 JSON 中用 `avatar_data` 提交纯 Base64，省略保留，null 恢复默认。代理需要允许编码后的请求体，建议至少 3 MiB。保存失败时资料及文件引用随事务回滚。

## 升级与回退

首版结构已纳入 `0001_initial`。已有库按[开发库切换流程](deployment_and_upgrade.md#已有开发库)操作。回退时恢复配套代码和备份。验证会话版本、强制改密和临时密码。单独切换基线不会撤销会话。从更早的旧链升级涉及会话版本时，客户端须支持 401 后重新登录。
