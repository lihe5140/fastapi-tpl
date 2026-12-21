# FastAPI Template Backend

本项目使用 Python 3.12（最低 3.12.15）、本机 MySQL 和 Redis。Python、虚拟环境和依赖均由 uv 管理。

## 本地环境

`.python-version` 指定 uv 创建项目虚拟环境时使用的 Python 版本范围。数据库配置放在 `env/.env.dev`，该文件已加入忽略规则，不会提交到版本控制。请先确认本机 MySQL（3306）和 Redis（6379）服务已由你自己的本地方式启动。

如果你要使用另一套本地凭据，修改 `env/.env.dev`。首次安装依赖：

```bash
cd backend
uv venv --managed-python
./run.sh sync
```

已有符合版本要求的 `.venv` 时可直接复用。修改 `pyproject.toml` 中的依赖后，运行 `./run.sh compile` 更新锁定清单 `requirements.txt`，再运行 `./run.sh sync` 同步依赖。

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
./run.sh dev
```

Swagger UI（`/docs`）和 ReDoc（`/redoc`）使用 `backend/static/swagger` 内的资源，部署时请包含此目录。仅公开 `/static/swagger/`，不要将整个 `backend/static` 映射为公开目录。私有上传默认写入 `backend/static/upload`，可用 `STORAGE_LOCAL_ROOT` 覆盖，已有文件请参阅[迁移说明](../docs/file_management.md)。

开发服务默认监听 `0.0.0.0:8000`。本机可打开 <http://127.0.0.1:8000/docs>，局域网内的设备可打开 `http://<服务器局域网IP>:8000/docs`。可通过 `APP_HOST` 和 `APP_PORT` 覆盖监听地址和端口。

其他命令包括 `./run.sh init`、`./run.sh upgrade`、`./run.sh reset` 和 `./run.sh admin-create --username admin`。新增数据库字段后使用 `./run.sh revision "迁移说明"` 生成迁移，再检查迁移内容并运行 `./run.sh upgrade`。

## 已实现接口

- `GET /health/live` 与 `GET /health/ready`
- 管理员登录、刷新、退出、当前账号：`/api/v1/admin/auth/*`
- 管理后台菜单维护和当前管理员动态菜单：`/api/v1/admin/menus`；`GET /api/v1/admin/menus/current` 返回 ProLayout 菜单树
- 用户邮箱/手机号密码注册、登录、刷新、退出、当前账号：`/api/v1/app/auth/*`
- 用户本人资料读取和更新：`/api/v1/app/profile`
- 管理员角色、Casbin `g` 角色绑定、`p` API/菜单权限及数据库中的 API 权限资源目录（`./run.sh sync-resources` 同步）：`/api/v1/admin/*`
- 管理员账号创建/启停/软删除、登录日志和操作审计查询：`/api/v1/admin/accounts`、`/api/v1/admin/logs/*`
- 两套独立 JWT 签发配置和 Refresh Token 表；Refresh Token 轮换、重放检测和登录审计
- Casbin 策略版本写入 MySQL，Redis Pub/Sub 快速通知，多实例定期从 MySQL 校准

用户侧短信验证码和微信登录需要供应商凭据及回调配置，本版本只实现本地密码身份，不会假装这些外部登录已经接通。当前注册会保存邮箱/手机号标识，但不验证标识归属；仅供本地开发使用。生产配置默认关闭注册，接通邮箱/短信验证流程后再开放。Access Token 是短时 JWT；退出会撤销 Refresh Token，已签发 Access Token 最迟在其过期时失效。

### Ant Design Pro 动态菜单与静态路由

前端路由和页面组件仍由 Ant Design Pro 的静态路由配置维护；后台菜单只提供导航数据，不下发或动态加载组件。菜单 `name` 是中文显示名称，`code` 是 Casbin 菜单授权使用的稳定编码，`path` 应与前端静态路由路径一致。`GET /api/v1/admin/menus/current` 会按管理员所属角色的 Casbin `MENU` 策略过滤菜单，并返回 `name`、`path`、`icon`、`children`、`target`、`hideChildrenInMenu`、`flatMenu` 和 `hideInBreadcrumb` 等 ProLayout 菜单字段。

`frontend-admin` 使用管理员登录接口获取 JWT，并在 ProLayout 的 `menu.request` 中请求当前菜单。管理员账号、角色、菜单维护页面调用本后端管理 API；前端静态路由仍需与菜单配置中的路径对应。

账号通过 `POST /api/v1/admin/accounts` 或 `PATCH /api/v1/admin/accounts/{account_id}` 设置单个 `role_id`，可分配选项来自 `GET /api/v1/admin/role-options`。角色编辑器读取 `GET /api/v1/admin/role-permission-tree` 和角色详情，一次提交基本信息与 `permissions` 到角色创建或更新接口。服务端将菜单及操作解析为 Casbin 的 MENU 和 HTTP 方法策略，详见[管理说明](../docs/admin_operations.md)。

## 本地依赖配置

`env/.env.dev.example` 是配置模板；`env/.env.dev` 是本机私密配置。Redis 是必需依赖，应用启动和就绪检查都会验证 Redis。数据库或 Redis 未运行时，应用会明确启动失败。
