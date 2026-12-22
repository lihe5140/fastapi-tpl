# 模板变更记录

当前尚无正式发布版本。以下版本号记录开发阶段的变更，独立于 API 版本、Alembic 修订号和上游 Ant Design Pro 版本。

## 0.2.1（待发布）

### 操作审计

- [0004_operation_audit](docs/deployment_and_upgrade.md#操作审计升级) 增加请求 ID、业务标识、脱敏请求载荷和变更前后值。历史记录无载荷，摘要在读取时按白名单过滤。列表的客户端标识和错误信息移至详情。
- 操作日志支持按请求和业务标识筛选。新增「查看详情」「查看载荷与变更」两项授权。「日志保留」改名为「日志配置」，增加采集开关和大小限制。

### 接口文档

- 在 [api/tags.py](backend/app/api/tags.py) 集中维护 14 个接口分组的名称、说明及顺序，增加分组注册与覆盖检查。
- 为 91 个接口补充中文 `description`，覆盖全部 116 个 OpenAPI 操作。另补充企业设备示例的两个接口。已有库从上一开发提交升级时，先运行 `./run.sh check-resources`。本次只更新 80 项 API 资源的说明，确认无新增、退役或撤权后执行 `./run.sh sync-resources`，再复查差异。

### 菜单编码

- [0003_menu_codes](docs/deployment_and_upgrade.md#菜单编码升级) 统一 11 个内置菜单编码，并迁移已有菜单授权。新增菜单按路由自动生成点分隔编码，允许手动调整，外链手填。编辑路由保持已有编码。

### API、生产环境与业务开发

- 增加[统一错误响应、请求编号和分页约定](docs/api_and_business.md)，保留 HTTP 状态和旧版 detail。生产启动校验凭据、代理、跨域、登录参数及文件目录，生产文档默认关闭。
- 资产示例支持详情、编辑、软删除、批量启停、筛选排序、部门、分类、附件、操作审计及本人范围。追加 0002_asset_example 和四条权限，见[升级流程](docs/deployment_and_upgrade.md#资产示例升级)。
- [后续开发计划](docs/next_version_plan.md)列出角色范围、运维、外部服务及发布验收。

### 数据库表前缀

- 初始迁移支持 `DATABASE_TABLE_PREFIX`，默认空值保留原表名。已有安装可以[预览和切换前缀](docs/deployment_and_upgrade.md#数据库表前缀)。迁移历史表名、权限码、API 及菜单路径保持不变。

### 部署与工作台

- 增加[单机 Compose 部署](docs/compose.md)、备份、恢复、升级检查和[发布预检](scripts/prepare_release.sh)。[验收结果](docs/release_readiness.md)记录环境及未验证项。
- 工作台按菜单和列表权限展示用户、管理员、角色、资产总数。默认构建不再注册分析和监控示例路由，相关旧书签将进入 404。
- 开发库切换时对齐旧版内置用户菜单和管理表注释。旧用户权限资源的显示名称可能需要同步，接口路径和权限码未因改名变更。

### 客户端用户管理调整

- 新增[独立的后台新增开关](docs/client_users.md#注册与后台新增)，默认关闭。开启后仍需新增权限。新增请求仅接受登录方式、标识和临时密码，停用必须提供原因。手机号与邮箱按完整值查询。
- 移除后台修改个人资料和删除客户端用户的接口。新增内部备注和管理信息权限，原编辑权限不自动转换。已有库需[升级到当前迁移头并同步权限](docs/deployment_and_upgrade.md#客户端用户管理升级)。

### 已有开发库切换

- 将首版发布前的全部模板迁移合并为 [0001_initial](backend/migrations/versions/0001_initial.py)，覆盖 24 张业务表。新开发库通过 `./run.sh init` 建表并导入初始数据。
- **旧链首条迁移与新基线同名，不能只凭版本号判断结构完整。** 已有库先备份并在副本演练，按[开发库切换说明](docs/deployment_and_upgrade.md#已有开发库)操作。
- 新增 [rebase_dev](backend/scripts/rebase_dev.py)。默认只检查，显式传入 `--apply` 后按旧版本补齐缺少的用户管理表或更新旧注释和内置菜单名称，核对结构后切换版本记录。切换不重放种子、时间转换或授权变更。回退需恢复备份和匹配的代码，执行 `downgrade base` 会删除业务表。

### 管理端与业务模块

- 增加[公共骨架屏](docs/development_standards.md#管理端加载反馈)，延迟 200ms 显示。列表首次加载保留表头，管理员、角色和部门编辑抽屉可在加载期间关闭，加载失败时支持重试。
- 默认首页改为工作台，增加分析页、监控页、异常页和个人中心。简化账号密码登录页，调整侧边布局、面包屑、表格间距和多级菜单图标。
- 管理员账号增加部门树、筛选、单角色选择和状态设置。角色列表支持分页，在新增、编辑抽屉中统一配置菜单及 API 权限。
- 菜单编辑支持目录、菜单和外链，使用 Ant Design 图标选择器。审计日志和开发工具独立为顶级菜单。
- 新增[部门管理](docs/department_management.md)和[客户端用户管理](docs/client_users.md)，支持部门成员查询、客户端账号管理、强制改密和会话撤销。
- 新增[系统参数](docs/system_config.md)、[数据字典](docs/data_dictionary.md)及 [SMTP 测试邮件](docs/mail.md)，支持按组授权、查看配置历史和锁定部署参数。
- 新增[文件管理](docs/file_management.md)，支持本地存储实例、私有文件访问、头像引用、回收站和清理任务。

### 接口与路径兼容

- 管理端路由按页面领域拆分，认证、系统管理、审计日志和开发工具使用 `/auth`、`/system`、`/logs` 和 `/developer`。保留[旧地址跳转](docs/deployment_and_upgrade.md#前端路由兼容)、菜单编码和已有授权。企业扩展入口移至 `frontend-admin/config/routes/business.ts`。
- API 权限资源持久化，支持查询关联角色。权限资源和 Casbin 策略列表改为分页对象，原来直接读取数组的调用方需按[分页说明](docs/deployment_and_upgrade.md#权限资源和策略列表分页)读取 `items` 并处理后续页。
- 本地上传默认目录改为 `backend/static/upload`，已有部署需[保留原路径或迁移文件](docs/file_management.md)。Swagger UI 和 ReDoc 从 `backend/static/swagger` 加载本地资源。
- 数据库时间统一按中国标准时间处理。后端按 [admin、app 和 shared](docs/backend_module_refactor.md) 重组，保留既有权限编码和 API 路径。

### 开发与验收

- 补充[开发规范](docs/development_standards.md)、[项目 Skills 与协作约定](AGENTS.md)，增加契约基线、静态检查、空库初始化和迁移回退检查。
- 增加[企业设备台账示例](examples/enterprise/)和[跨版本升级恢复演练](docs/stage_checks.md)，验证旧库切换、授权保留、部门生成列恢复及私有文件完整性。

## 0.2.0（开发阶段）

- 新增管理员自行改密、临时密码重置、全部设备会话撤销和相应审计。后台创建的账号首次登录须改密。
- 新增资产登记示例，提供分页、名称筛选、登记表单和独立的读取、写入与菜单权限。
- 支持构建时设置企业名称、标识和登录标题。头像菜单的「关于系统」、页脚和 OpenAPI 显示模板版本。
- 增加按保留天数预览、清理审计记录的命令，以及全新安装和旧版升级的 CI 检查。

## 0.1.0（开发阶段）

- 建立管理员与客户端用户两套认证体系，提供 Casbin 角色与菜单授权、管理员管理、审计日志及健康检查。
