# 系统配置与参数设置

管理员从「系统配置 → 参数设置」按组保存。当前为单企业全局配置，同一部署中的所有实例应使用一致的环境变量。模板版本保持不变，配置版本按组独立递增。

| 分组 | 默认值来源 | 生效时机 |
| --- | --- | --- |
| 基础配置 | 前端品牌文件提供名称和登录标题，页脚默认关闭 | 保存后刷新当前后台品牌，其他页面下次加载时读取 |
| [邮件配置](mail.md) | 默认关闭，部署提供独立密钥和 SMTP 允许列表 | 保存后用于下次测试发送 |
| 登录限制 | LOGIN_RATE_LIMIT、LOGIN_RATE_WINDOW_SECONDS、ADMIN_LOGIN_MAX_FAILURES、ADMIN_LOGIN_LOCK_MINUTES | 后续认证请求使用新阈值，已开始的限流窗口和已有锁定保留原到期时间 |
| 用户注册 | USER_REGISTRATION_ENABLED | 下一次客户端注册请求，已有用户登录不受影响 |
| 日志保留 | AUDIT_RETENTION_DAYS 作为两类日志的初始天数 | 下一次运行清理命令时，登录日志与操作日志分别计算截止时间 |
| [文件上传](file_management.md) | 部署定义的存储实例、格式及大小上限 | 新上传请求读取新配置，历史文件继续使用原存储实例 |

基础配置中的系统名称、登录标题和描述、页脚开关、版权和备案信息通过 `GET /api/v1/public/settings` 公开，勿填写内部信息。接口暂不可用时前端使用本地品牌配置。

## 授权与变更

在角色管理中勾选「参数设置」查看基础配置，再按需授予其他组的查看、修改、恢复默认权限。修改与恢复默认分别授权，各自包含本组读取权限。查看变更记录还需对应组的读取权限。恢复默认会移除该组未锁定的自定义值，不能指定历史版本回滚。

管理接口前缀为 `/api/v1/admin/settings`。先用 `GET /groups` 获取可见分组，再用 `GET /groups/user` 获取表单定义、当前值和 revision。假设返回版本为 3，关闭注册时向 `PUT /groups/user` 提交以下内容。

```json
{"revision": 3, "values": {"registration_enabled": false}}
```

只提交变动字段。若返回 409，重新加载并核对其他管理员的变动。恢复默认向 `POST /groups/user/reset` 仅提交最新 revision。通过 `GET /history?group=user&page=1&page_size=10` 查看修改人和字段差异。操作审计只记录分组、版本和变动字段名。

## 部署锁定与日志清理

例如，部署方可在后端环境文件中强制关闭客户端注册，并固定管理员失败次数上限。

```dotenv
USER_REGISTRATION_ENABLED=false
ADMIN_LOGIN_MAX_FAILURES=5
CONFIG_LOCKED_KEYS=["user.registration_enabled","security.admin_login_max_failures"]
```

修改环境后重启各实例。普通锁定项使用部署默认值，后台不可编辑，恢复默认也不会删除其历史覆盖值。解除锁定前检查原有值，因为它会重新生效。未锁定项优先使用数据库覆盖值，保存为默认值时取消覆盖。启动时校验锁定键和环境默认值。请求上限为 1–100 次，窗口为 1–3600 秒，连续失败上限为 3–10 次，锁定时长为 5–1440 分钟，保留天数为 1–3650 天。

在 backend 目录执行 `uv run --no-sync python -m scripts.prune_logs` 预览。输出的 `cutoffs_china_time` 按表列出中国时间截止点，替代旧字段 `cutoff_utc`。确认备份和保留期限后添加 `--apply` 才会删除过期日志。保存配置本身不会执行删除，也不会创建定时任务。

## 升级与回退

1. 备份数据库，检查环境值范围和自定义菜单是否占用 /settings 或 /settings/parameters。
2. 在 backend 目录指定目标 APP_ENV_FILE 后执行 `./run.sh upgrade` 和 `./run.sh sync-resources`，重启后端并部署配套前端。0008_system_config 新增 sys_config、sys_config_revision、sys_config_history 三张表。已有标准菜单的库会补齐配置菜单，新库通过初始化数据写入。路径冲突时需手动核对菜单，避免覆盖企业自定义入口。
3. 使用管理员验证四个分组及普通角色的访问范围。使用旧代码回退前先备份配置和历史。在停止新服务后执行 `uv run --no-sync alembic downgrade 0007_admin_bio` 会删除三张表及符合迁移条件的配置菜单。恢复旧代码后按旧版本同步权限资源，核对角色授权。
4. 后端按数据库名、分组和数据库版本号读取 Redis 缓存，旧键 300 秒过期。若恢复备份或重建同名库导致版本号复用，恢复流量前清理该库的 `tpl:settings:<数据库名>:*` 缓存或等待过期。

## 后续扩展

在 [注册表](../backend/app/modules/system_config/registry.py) 中定义 Pydantic 字段、中文说明、默认值及约束，加入 GROUPS，再对接具体业务并同步权限资源。表单根据字段定义渲染。每次写入会在同一事务中更新版本、差异历史和操作审计。常规字段仅用于非敏感参数。邮件授权密码使用独立加密和脱敏处理，不能将云存储密钥作为普通字段注册。

独立的[数据字典管理](data_dictionary.md)已接入。后续结合[文件、部门与客户端用户计划](file_department_user_plan.md)继续接入云存储驱动和会员规则。云凭据需先设计凭据引用、脱敏和连接测试，再接入管理页。
