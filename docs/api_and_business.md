# 接口规范、生产检查与标准业务示例

面向当前单企业模板。新业务可按[资产后端](../backend/app/modules/admin/assets/)和[资产页面](../frontend-admin/src/pages/assets/index.tsx)开发。企业自有代码的升级演练见 [examples/enterprise](../examples/enterprise/)。

## API 约定

- 保留 v1 成功响应、HTTP 状态和原有路径。创建返回 201，操作无返回值时使用 204。文件下载、健康检查及兼容旧客户端的角色数组维持原协议。
- 新分页接口使用 `PageQuery` 和 `PageResult[T]`。从第 1 页开始，每页默认 20、最多 100。响应包含 `items`、`total`、`page`、`page_size`，允许附加领域字段。分页、计数共用同一条已过滤的查询。客户端提供排序字段，服务端通过固定映射选列，增加主键次序防止同值记录翻页漂移。
- 资产筛选接受 `name`、`department_id`、`category`、`status`、`created_from`、`created_to`。日期按北京时间 YYYY-MM-DD，包含首尾两天。排序使用 `sort_by=id|name|created_at|updated_at` 和 `sort_order=asc|desc`。新增时间字段按 ISO 8601 输出 +08:00，历史接口保留原格式。
- 业务错误抛出 `BusinessError(status, code, message)`。通用 HTTP 错误按状态映射，保留响应头与旧版 detail。前端按 HTTP 状态和 code 分支，用 message 展示，兼容只有 detail 的服务。不要依赖提示文字。OpenAPI 的 default 和默认参数校验响应引用 ApiError。

请求示例为 `GET /api/v1/admin/assets?page=1&page_size=20&sort_by=name&sort_order=asc`。查询不存在或超出范围的资产时返回 HTTP 404。

```json
{
  "code": "ASSET_NOT_FOUND",
  "message": "资产不存在或无权访问",
  "request_id": "demo-1001",
  "detail": "资产不存在或无权访问"
}
```

请求头 `X-Request-ID` 支持 1 至 64 位英文字母、数字、点、冒号、横线和下划线，缺失或非法会自动生成，响应头回传。请求校验失败返回 422，detail 数组只保留 loc、type、msg。内部异常按请求编号排查，生产客户端不需要访问堆栈。代理直接返回的错误不经过 FastAPI。

| HTTP | 常见错误码 | 客户端处理 |
| --- | --- | --- |
| 401 / 403 | UNAUTHENTICATED、FORBIDDEN、ASSET_FIELD_FORBIDDEN | 复用刷新令牌流程或提示缺少权限 |
| 404 | NOT_FOUND、ASSET_NOT_FOUND、ASSETS_DISABLED | 关闭失效详情并刷新 |
| 409 | ACCOUNT_USERNAME_EXISTS、ROLE_CODE_EXISTS、CONFLICT | 保留表单，提示解决冲突 |
| 422 | VALIDATION_ERROR、ASSET_CATEGORY_INVALID、ASSET_DEPARTMENT_INVALID | 校验字段并刷新可选项 |
| 429 / 500 / 503 | RATE_LIMITED、INTERNAL_ERROR、SERVICE_UNAVAILABLE | 遵守重试提示，记录请求编号，避免自动重放写请求 |

## 生产启动检查

部署必须显式设置 `ENVIRONMENT=prod`。默认环境仍是 dev。除 dev、development、test、testing 外执行生产检查，生产启动只核对权限差异。多个实例使用一致的配置，变更后重启。

| 配置 | 检查与运维要求 |
| --- | --- |
| DEBUG、API_DOCS_ENABLED | 禁止生产调试。生产默认关闭 Swagger、ReDoc 和 OpenAPI。临时显式开启时由网关限制访问。 |
| ADMIN_JWT_SECRET_KEY、USER_JWT_SECRET_KEY | 使用两把独立随机密钥，各不少于 32 字符。拒绝相同值和模板占位符。两端访问、刷新有效期及登录限流、锁定参数必须为正。 |
| DATABASE_PASSWORD、REDIS_URL | 数据库密码不可为空或使用示例。Redis 使用带认证的 redis 或 rediss URL。启动测试 Redis 和数据库连通性。 |
| CORS_ORIGINS、FORWARDED_ALLOW_IPS | 同源用空数组，跨域逐个填写精确 HTTPS 来源。将可信代理地址传给 Uvicorn 进程。仅当 API 网络隔离、入口代理覆盖转发头时，才能配合 TRUST_ISOLATED_PROXY_NETWORK=true 使用星号。程序无法判定网络隔离是否真实成立。 |
| MAIL_ENCRYPTION_KEY | 未配置邮件凭据可省略。填写时须为独立 Fernet 密钥，数据库已有 SMTP 密文时启动必须可解密。备份必须保留对应密钥。 |
| AVATAR_DIR、STORAGE_LOCAL_ROOT、STORAGE_LOCAL_INSTANCES | 挂载独立可写的绝对路径，不得互相嵌套或与 static/swagger 重叠。启动执行临时写入测试。禁止通过 Web 服务器直接公开上传目录。 |

## 从资产示例扩展业务

1. 默认 `ASSETS_ENABLED=true`。设为 false 后重启，当前菜单隐藏，资产 API 返回 404。保留数据库表、静态路由、资源编码与原授权，避免移除功能引发策略退役。新装关闭后再启用可单独运行 `uv run --no-sync python -m scripts.seed_asset_categories`。该命令仅补建缺失的资产分类字典，已有字典由企业维护。
2. 后端按权限前缀建包，模型按需组合 AuditMixin、SoftDeleteMixin，注册到数据库元数据。时间及操作者由服务端写入。创建迁移并在空前缀与带前缀的库验证。企业扩展以当前模板头为起点，参见[设备迁移示例](../examples/enterprise/enterprise_01.py)。出现两个独立迁移头时，评审依赖和执行顺序后新增合并修订。
3. 在 service 中统一过滤软删除和数据范围。默认 `ASSET_DATA_SCOPE=all`，有相应接口授权的账号可操作全公司资产。self 只允许本人创建，包含超级管理员，历史记录创建人为空时无法访问。先确认历史归属再切换。部门是业务字段，尚无角色级部门隔离。
4. 登记只要求 name。编辑必须提交 name，省略可选字段保留原值，显式 null 清空。分类使用 asset_category 的启用值，部门需启用。关联字段变更额外校验字典读取、部门分配及文件列表权限。附件仅绑定本人私有文件，其他人只能看到关联状态。删除为软删除并解除引用，不删除文件本体。批量启停每次最多 100 项，任一不可访问则整批不写入。业务变更及操作日志在同一事务提交。
5. 注册路由、菜单动作和基线。只读检查后再同步。普通角色按需授权查看、详情、登记、编辑、启停和删除。编辑依赖详情。使用附件需文件列表权限，上传另需上传及限制查询权限。企业自有路由写入 config/routes/business.ts，页面使用 AdminTable、AdminEditorDrawer、DictSelect、DepartmentTreeSelect、PrivateFileSelect。
6. 复跑[阶段验收](stage_checks.md)，特别核对只读账号、错误响应、非法排序、跨范围批次、引用文件删除保护、菜单关闭和历史数据。通用部门范围及导出安排在[下一版本](next_version_plan.md)。
