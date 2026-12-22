# FastAPI + Ant Design Pro 企业管理后台

面向中小企业的单企业管理后台模板，采用 FastAPI、SQLAlchemy 2、MySQL、Redis 和 Ant Design Pro。项目提供独立的管理员与客户端用户认证、角色授权和常用管理模块，可从「资产登记」示例开始扩展业务。

参阅[API 规范、生产检查与标准业务示例](docs/api_and_business.md)和[下一版本计划](docs/next_version_plan.md)。

**当前开发版本为 `0.2.1`，尚未发布首个正式版本。** 已使用旧版开发库的项目，请先阅读[开发库切换说明](docs/deployment_and_upgrade.md#已有开发库)。

[变更记录](CHANGELOG.md) · [开发规范](docs/development_standards.md) · [部署、升级与恢复](docs/deployment_and_upgrade.md)

## Docker Compose 快速部署

在具备 Docker Compose v2、Bash、Python 3.12 和 GNU 工具的 Linux 主机上，从仓库根目录执行以下命令。首次安装需要空的专用数据卷，并会交互式设置管理员密码。

```bash
./deploy/manage.sh configure
./deploy/manage.sh install admin
./deploy/manage.sh status
```

默认访问 `http://127.0.0.1:8080`。安装前请单独保管 `deploy/.env`。已有数据请使用[升级和恢复流程](docs/compose.md)，不要重复初始化。详见[本轮验收报告](docs/release_readiness.md)。

## 功能概览

| 模块 | 已实现的能力 |
| --- | --- |
| 工作台与个人中心 | 默认进入工作台，按菜单和接口权限显示业务总数，支持查看和修改个人资料、更换头像、修改密码 |
| [系统管理](docs/admin_operations.md) | 管理员筛选、[部门树与成员归属](docs/department_management.md)、单角色分配、菜单与 API 授权、密码重置、会话撤销 |
| 开发工具与审计日志 | 查看 API 权限资源、关联角色和 Casbin 策略，查询登录日志和操作日志，按权限查看脱敏载荷和字段变更 |
| [系统配置](docs/system_config.md) | 分组参数、配置历史、部署锁定、[数据字典](docs/data_dictionary.md)、[SMTP 配置与测试](docs/mail.md) |
| [文件管理](docs/file_management.md) | 私有文件上传、预览、业务引用和回收站，支持多个本地存储实例，云存储驱动待接入 |
| [客户端用户管理](docs/client_users.md) | 自主注册、受控代建、内部备注、停用与强制退出，客户端与管理端使用独立 JWT 密钥 |
| 资产登记 | 分页筛选排序、详情、增改、软删除、批量启停、部门与分类、私有附件及操作审计 |

部门用于组织人员，角色决定访问权限。变更管理员所属部门不会自动改变其授权。

## 本地快速开始

准备 Python `>=3.12.15,<3.13`、uv、MySQL 8、Redis、Node.js 22+ 和 pnpm 10.30.3+。启动 MySQL 和 Redis，使用独立的开发库。后端启动和运行均依赖 Redis。

### 1. 准备后端配置

从仓库根目录执行以下命令。已有的本地配置会保留。

```bash
cd backend
uv venv --managed-python
./run.sh sync
cp -n env/.env.dev.example env/.env.dev
chmod 600 env/.env.dev
.venv/bin/python -c 'import secrets; print(secrets.token_hex(32)); print(secrets.token_hex(32))'
```

编辑 `backend/env/.env.dev`，填写 `DATABASE_*` 和 `REDIS_URL`。将最后一条命令生成的两行随机值分别填入 `ADMIN_JWT_SECRET_KEY` 和 `USER_JWT_SECRET_KEY`。请勿提交本地配置或密钥。

### 2. 首次初始化并启动后端

仅在全新的开发环境执行前两条命令。若目标库尚未创建，MySQL 账号需要有建库权限。按终端提示设置首个管理员的密码。

```bash
./run.sh init
./run.sh admin-create --username admin
./run.sh dev
```

日常启动只需在 `backend/` 执行 `./run.sh dev`。启动后可访问[就绪检查](http://127.0.0.1:8000/health/ready)、[Swagger UI](http://127.0.0.1:8000/docs) 和 [ReDoc](http://127.0.0.1:8000/redoc)。

### 3. 启动管理端

在第二个终端从仓库根目录执行以下命令。

```bash
cd frontend-admin
pnpm install --frozen-lockfile
pnpm dev
```

打开 [管理后台](http://localhost:5096)，使用刚创建的管理员登录。若登录失败，先确认后端就绪，再核对[开发代理](frontend-admin/config/proxy.ts)的目标地址。后端使用其他地址时，可设置 `UMI_APP_BACKEND_API_BASE_URL` 后重启前端开发服务。

### 4. 验证角色权限

1. 用管理员在「资产登记」添加一条记录。
2. 在「系统管理 → 角色管理」创建只读角色，授予「资产登记 → 查看」权限。
3. 在「管理员账号」新建员工并选择该角色。使用员工账号登录并完成首次改密，确认能查看记录且无法新增。

## 项目结构与业务扩展

| 目录或文件 | 用途 |
| --- | --- |
| [backend/app/api/v1](backend/app/api/v1/) | 汇总管理端、客户端和公开接口 |
| [backend/app/modules](backend/app/modules/) | `admin/` 放管理端模块，`app/` 放客户端模块，`shared/` 放跨端服务 |
| [backend/migrations/versions](backend/migrations/versions/) | Alembic 数据库结构迁移 |
| [backend/scripts/data](backend/scripts/data/) | 初始化菜单、角色等种子数据 |
| [frontend-admin/src/pages](frontend-admin/src/pages/) | 按业务领域组织管理页面 |
| [frontend-admin/config/routes](frontend-admin/config/routes/) | 静态路由声明，企业自有页面从 `business.ts` 接入 |
| [examples/enterprise](examples/enterprise/) | 独立的企业设备台账扩展示例与升级演练 |

新增业务时，先确定稳定的权限编码，再按[后端模块规范](docs/backend_module_refactor.md)组织代码。在 [permissions.py](backend/app/modules/admin/permissions.py) 注册菜单操作，保持后端菜单路径与前端静态路由一致。项目协作约定和 Codex Skills 见 [AGENTS.md](AGENTS.md)。

## 数据库与版本维护

- [0001_initial](backend/migrations/versions/0001_initial.py) 是初始基线，后续 [0002_asset_example](backend/migrations/versions/0002_asset_example.py) 增加资产字段，[0003_menu_codes](docs/deployment_and_upgrade.md#菜单编码升级) 迁移内置菜单编码与授权，[0004_operation_audit](docs/deployment_and_upgrade.md#操作审计升级) 增加请求追踪、业务标识和审计载荷。基线按 [DATABASE_TABLE_PREFIX](docs/deployment_and_upgrade.md#数据库表前缀) 直接创建全部 24 张业务表。已有开发库请先[核对并切换基线](docs/deployment_and_upgrade.md#已有开发库)，即使旧修订也叫 `0001_initial`。初始化流程另行写入角色、菜单和权限资源。
- **旧开发库请勿直接执行初始化、重置或强制标记版本。** 旧链也包含同名的 `0001_initial`。请按[切换流程](docs/deployment_and_upgrade.md#已有开发库)备份、核对旧链末版及实际表结构。
- 生产环境按[首次生产部署](docs/deployment_and_upgrade.md#首次生产部署)配置密钥、持久化目录和首个管理员。默认上传目录 `backend/static/upload` 存放私有文件，禁止直接公开整个 `static/` 目录。
- 模板版本由 [VERSION](VERSION)、后端和前端包版本共同维护。发布前按[分阶段验收说明](docs/stage_checks.md)验证全新安装、企业升级和备份恢复。
