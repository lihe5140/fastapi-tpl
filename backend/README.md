# FastAPI Template Backend

本项目使用本机 Python 3.12.15、MySQL 和 Redis，不通过 Docker 创建或启动数据库服务。依赖由 `uv pip` 管理。

## 本地环境

`backend/.venv` 已指向 Python 3.12.15。数据库配置放在 `env/.env.dev`，该文件已加入忽略规则，不会提交到版本控制。请先确认本机 MySQL（3306）和 Redis（6379）服务已由你自己的本地方式启动。

如果你要使用另一套本地凭据，修改 `env/.env.dev`。首次安装依赖：

```bash
cd backend
uv pip compile pyproject.toml --python .venv/bin/python -o requirements.txt
uv pip sync --python .venv/bin/python requirements.txt
```

每次改动 `pyproject.toml` 后重新执行 `uv pip compile` 和 `uv pip sync`。`requirements.txt` 是提交到项目中的锁定依赖清单。

## 初始化

数据库名由 `DATABASE_NAME` 配置，当前默认是 `app_db`。一键初始化开发库：

```bash
./run.sh init
```

`init` 会创建数据库（已存在则保留）、应用 Alembic 迁移，并从 `scripts/data/` 导入角色、菜单和 Casbin 初始策略。默认菜单对应管理员账号、角色与权限、审计日志等后端功能，菜单名称为中文。种子脚本可重复执行，不会覆盖已有角色或菜单配置；若菜单表已有记录，会保留整张菜单表并跳过默认菜单，避免添加重复路由。随后交互式创建第一个管理员：

```bash
./run.sh admin-create --username admin
```

管理员密码至少 8 位，通过终端交互输入，不放入命令参数或环境文件。首次创建的管理员会绑定 `super_admin`；已有超级管理员后，新账号默认进入 `operator` 角色，该角色默认没有业务菜单和业务 API 权限，只能读取当前管理员信息及退出登录，也可用 `--role-code` 指定已存在角色。不要在生产环境使用开发用 root 数据库账号。

开发数据需要清空重建时运行 `./run.sh reset`。命令会先显示目标数据库名称，要求输入 `RESET`，然后通过 Alembic 删除并重建迁移管理的表，再重新导入种子数据。该命令只允许 `ENVIRONMENT=dev`，会删除数据库中现有业务数据和管理员账号；完成后需重新运行 `./run.sh admin-create`。重置不会启动、停止或删除本机 MySQL/Redis 服务。

## 启动

```bash
.venv/bin/uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

OpenAPI 文档：<http://127.0.0.1:8000/docs>

也可以通过 `./run.sh` 使用统一入口，例如 `./run.sh dev`、`./run.sh init`、`./run.sh upgrade`、`./run.sh reset`、`./run.sh admin-create --username admin`。新增数据库字段后使用 `./run.sh revision "迁移说明"` 生成迁移，再检查迁移内容并运行 `./run.sh upgrade`。

## 已实现接口

- `GET /health/live` 与 `GET /health/ready`
- 管理员登录、刷新、退出、当前账号：`/api/v1/admin/auth/*`
- 管理后台菜单维护和当前管理员动态菜单：`/api/v1/admin/menus`；`GET /api/v1/admin/menus/current` 返回 ProLayout 菜单树
- 用户邮箱/手机号密码注册、登录、刷新、退出、当前账号：`/api/v1/app/auth/*`
- 用户本人资料读取和更新：`/api/v1/app/profile`
- 管理员角色、Casbin `g` 角色绑定、`p` API/菜单权限及代码权限资源清单：`/api/v1/admin/*`
- 管理员账号创建/禁用、登录日志和操作审计查询：`/api/v1/admin/accounts`、`/api/v1/admin/logs/*`
- 两套独立 JWT 签发配置和 Refresh Token 表；Refresh Token 轮换、重放检测和登录审计
- Casbin 策略版本写入 MySQL，Redis Pub/Sub 快速通知，多实例定期从 MySQL 校准

用户侧短信验证码和微信登录需要供应商凭据及回调配置，本版本只实现本地密码身份，不会假装这些外部登录已经接通。当前注册会保存邮箱/手机号标识，但不验证标识归属；仅供本地开发使用。生产配置默认关闭注册，接通邮箱/短信验证流程后再开放。Access Token 是短时 JWT；退出会撤销 Refresh Token，已签发 Access Token 最迟在其过期时失效。

### Ant Design Pro 动态菜单与静态路由

前端路由和页面组件仍由 Ant Design Pro 的静态路由配置维护；后台菜单只提供导航数据，不下发或动态加载组件。菜单 `name` 是中文显示名称，`code` 是 Casbin 菜单授权使用的稳定编码，`path` 应与前端静态路由路径一致。`GET /api/v1/admin/menus/current` 会按管理员所属角色的 Casbin `MENU` 策略过滤菜单，并返回 `name`、`path`、`icon`、`children`、`target`、`hideChildrenInMenu`、`flatMenu` 和 `hideInBreadcrumb` 等 ProLayout 菜单字段。

当前 `frontend-admin` 仍使用模板 Mock 登录，尚未携带后端 JWT 调用此接口；前端正式接入时，需要先切换到管理员登录接口，再在 ProLayout 的 `menu.request` 中请求当前菜单。ProLayout 的远程菜单仍需与前端已配置的静态路由路径对应。

菜单授权通过 `GET/PUT /api/v1/admin/roles/{role_id}/menus` 查询和整体替换，策略写入 `casbin_rule` 的 `p` 规则，操作值为 `MENU`；API 权限仍使用 HTTP 方法作为操作值，两类授权共用策略表但不会互相覆盖。现有菜单迁移时会获得 `legacy_menu_{id}` 编码，可在菜单编辑接口中改成静态路由编码，原角色菜单授权会随编码迁移。完成升级后，首次超级管理员账号可见全部启用且可见的菜单。

## 本地依赖配置

`env/.env.dev.example` 是配置模板；`env/.env.dev` 是本机私密配置。Redis 是必需依赖，应用启动和就绪检查都会验证 Redis。数据库或 Redis 未运行时，应用会明确启动失败。
