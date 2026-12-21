# FastAPI 通用开发模板技术方案

开发与发布请遵循[项目通用开发规范](development_standards.md)，其中列出了首版范围、持续集成与升级验收标准。

现有后端模块的调整计划见[按权限编码组织后端模块](backend_module_refactor.md)及[逐接口迁移对照表](backend_route_inventory.md)。

> **技术栈：** FastAPI + SQLAlchemy 2.x（异步）+ MySQL 8.x + Casbin + JWT  
> **架构定位：** 模块化单体、双账号体系、双认证边界、统一基础设施  
> **文档版本：** 1.0  
> **适用范围：** 可复用的后台管理系统、面向终端用户的业务平台及开放 API 服务

---

## 1. 建设目标与核心决策

本模板不是简单地把 FastAPI、ORM、JWT 和权限库拼接在一起，而是建立一套可复制、可扩展、便于维护的后端工程基础。

### 1.1 核心目标

1. 提供统一的项目结构、配置管理、数据库访问、日志、异常和响应规范。
2. 管理员与普通用户采用**完全独立的账号表、认证流程、Token 生命周期和安全策略**。
3. 使用 SQLAlchemy 2.x 异步 ORM 访问 MySQL。
4. 使用 Casbin 实现管理端 RBAC/API 权限控制。
5. 采用 JWT 进行身份认证，Refresh Token 可撤销、可轮换。
6. 业务模块按领域拆分，避免项目演变成庞大的全局 CRUD 目录。
7. 以模块化单体为起点，预留多 Worker、多实例和后续服务拆分能力。

### 1.2 关键架构决策

| 事项 | 决策 |
|---|---|
| 管理员与普通用户 | 两套独立身份体系，不共享账号表 |
| 管理员认证 | 企业内部账号、独立密码策略及登录入口 |
| 普通用户认证 | 手机号、邮箱、微信等用户侧登录方式 |
| JWT | 两套 Token 签发配置、受众和校验边界 |
| Casbin | 第一阶段主要用于管理端 RBAC/API 权限 |
| 数据库 | 同一个 MySQL 实例可以承载两套账号表，但逻辑隔离 |
| ORM | SQLAlchemy 2.x AsyncSession |
| 数据库迁移 | Alembic |
| 缓存 | Redis，必需基础设施 |
| 项目形态 | 模块化单体，不提前引入微服务 |
| 组织范围 | 单企业、单租户；第一阶段不实现租户隔离 |
| 部门 | 第一阶段不启用部门功能，资料字段可预留 |

**重要原则：两套账号体系可以共用技术组件，但不能共用身份边界。**

例如，两边可以共用 JWT 工具库、密码哈希库、短信/微信 SDK 的基础封装，但必须使用不同的 Token 密钥或密钥配置、不同的 `issuer` / `audience`、不同的 Token 类型和不同的用户查询逻辑。任何一套 Token 都不能被另一套 API 接受。

---

## 2. 总体架构

```mermaid
flowchart TB
    C1[管理端前端] --> A1[Admin API]
    C2[用户端 App / H5 / 小程序] --> A2[User API]

    subgraph APP[FastAPI 应用]
      A1 --> AM[管理员认证依赖]
      AM --> AJ[Admin JWT 验证]
      AJ --> AP[管理端 Casbin 授权]
      AP --> AS[管理端业务 Service]

      A2 --> UM[用户认证依赖]
      UM --> UJ[User JWT 验证]
      UJ --> US[用户业务 Service]

      AS --> AR[Repository / SQLAlchemy]
      US --> UR[Repository / SQLAlchemy]
    end

    AR --> DB[(MySQL)]
    UR --> DB
    AP --> CP[(Casbin Policy)]
    AS --> R[(Redis 必需)]
    US --> R
```

### 2.1 逻辑边界

| 边界 | 管理端 | 用户端 |
|---|---|---|
| API 前缀 | `/api/v1/admin` | `/api/v1/app` |
| 账号表 | `admin_account` | `user_account` |
| 资料表 | `admin_profile` | `user_profile` |
| 认证模块 | `admin/system/auth` | `app/auth` |
| JWT 校验 | Admin JWT | User JWT |
| Refresh Token | 管理端独立存储 | 用户端独立存储 |
| 安全策略 | 企业安全策略 | C 端/业务用户策略 |
| 生命周期 | 企业员工/运营人员 | 注册、注销、封禁等 |
| 权限控制 | Casbin RBAC | 用户业务规则，必要时另行授权 |

本模板第一阶段面向单企业、单租户场景，不增加 `tenant_id` 或租户隔离逻辑。暂不建设部门管理和部门数据权限；如保留管理员 `department_id`，字段允许为空，待部门功能落地后再启用。

管理端 API 与用户端 API 即使部署在同一个 FastAPI 进程，也应使用不同的路由分组和认证依赖。后续若安全要求提高，可以将管理端和用户端拆成两个独立部署入口，共用业务包和基础设施包。

---

## 3. 技术选型

| 模块 | 推荐技术 | 职责 |
|---|---|---|
| Web 框架 | FastAPI | 路由、依赖注入、OpenAPI |
| ORM | SQLAlchemy 2.x | 异步数据库访问 |
| MySQL 驱动 | `asyncmy` 或 `aiomysql` | 异步 MySQL 驱动，选定一种并锁定版本 |
| 数据库迁移 | Alembic | Schema 版本管理 |
| 数据校验 | Pydantic 2 | 请求、响应和配置校验 |
| 配置 | pydantic-settings | 环境变量和 `.env` |
| JWT | PyJWT | Token 签发与校验 |
| 密码哈希 | pwdlib + Argon2 | 密码安全存储 |
| 权限 | PyCasbin | 管理端 RBAC/API 授权 |
| Casbin Adapter | 异步 SQLAlchemy Adapter | 策略持久化，先验证版本兼容性 |
| 缓存/事件 | Redis | 必需基础设施；缓存、限流辅助、权限变更通知 |
| 日志 | 标准 logging 或 Loguru | 结构化日志 |
| 安全审计日志 | SQLAlchemy Async + MySQL | 登录事件与关键业务操作持久化 |
| 测试 | Pytest + HTTPX | 单元、集成和 API 测试 |
| 代码质量 | Ruff + mypy | 格式、Lint 和类型检查 |
| 部署 | Docker Compose | 本地开发与部署环境 |

### 3.1 异步使用规范

统一采用：

- `create_async_engine`
- `AsyncSession`
- `async_sessionmaker`
- `async def`
- `await`

一个请求使用一个独立的 `AsyncSession`。禁止把同一个 `AsyncSession` 共享给并发任务，也不要在每个请求中重新创建 Engine。

MySQL URL 示例：

```text
mysql+asyncmy://username:password@127.0.0.1:3306/app_db?charset=utf8mb4
```

也可以选用 `mysql+aiomysql://`。不要在同一项目中无必要地混用两种驱动。

---

## 4. 项目目录结构

当前后端实现的目录结构：

```text
backend/
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py
│   │   ├── security.py
│   │   ├── rate_limit.py
│   │   └── time.py
│   │
│   ├── database/
│   │   ├── base.py
│   │   ├── session.py
│   │   ├── dependencies.py
│   │   └── models.py
│   │
│   ├── modules/
│   │   ├── admin/
│   │   │   ├── system/         # auth、account、department、menu、role、policy、config、log
│   │   │   ├── user/account/   # 管理客户端用户
│   │   │   ├── assets/
│   │   │   ├── files/
│   │   │   ├── dict/
│   │   │   └── permissions.py
│   │   ├── app/auth/           # 用户认证与资料
│   │   └── shared/             # user/account、session、config、log、files、dict、mail
│   │
│   ├── permissions/
│   │   ├── admin_model.conf
│   │   └── ...
│   │
│   └── api/
│       └── v1/
│           ├── admin.py
│           ├── app.py
│           ├── public.py
│           ├── health.py
│           └── router.py
│
├── migrations/
│   ├── versions/
│   └── env.py
├── scripts/
│   ├── create_admin.py
│   └── create_database.py
├── env/
│   ├── .env.dev.example
│   └── .env.dev              # 本地私密文件，忽略提交
├── .gitignore
├── alembic.ini
├── pyproject.toml
├── requirements.txt
├── .python-version
└── README.md
```

### 4.1 模块职责

- `core`：配置、安全基础工具、异常、响应、日志和生命周期。
- `database`：Engine、Session、ORM Base 和数据库依赖。
- `modules/admin/`：管理端账号、认证、角色和策略管理。
- `modules/app/auth`：用户账号、认证和资料。
- `permissions`：Casbin 模型；策略读写由 `admin/system/policy` 管理。
- `api`：聚合路由，不承载业务逻辑。
- `system_log`：登录及关键业务审计日志，按领域模块管理。

### 4.4 领域模块扩展

所有系统能力和业务领域统一放在 `app/modules/` 下，不设置 `plugins/`、`plugin/` 等平行目录。新增领域以模块边界隔离，通过统一 API 聚合器显式注册路由；模块间通过 Service 接口协作，不相互导入对方的 ORM 私有实现。当前模块采用 `router.py`、`schemas.py`、`models.py`、`service.py` 和 `dependencies.py`；复杂查询或多数据源场景可增加 `repository.py`。HTTP 层只负责路由、校验与响应，Service 编排业务和事务，Repository 封装查询，Model 声明表结构。简单模块不必创建空文件。

所有环境统一以 Alembic 作为 Schema 版本来源，包括本地开发：空库通过 `upgrade head` 初始化，`reset` 清库后也必须通过迁移重建，再运行幂等种子。应用启动时不自动执行 `create_all`，避免 ORM 元数据与迁移版本漂移。种子数据应幂等、可重复执行，并避免将默认弱口令用于生产。

### 4.2 应用入口与命令行

`app/main.py` 提供 `create_app()` 和 Uvicorn 应用实例，负责加载配置、初始化必需的 MySQL/Redis 连接、装载 Casbin 策略并注册路由。Alembic 统一管理 Schema，迁移目录为项目根目录 `migrations/`；应用启动不自动执行 `create_all`。开发环境使用 `.venv/bin/uvicorn app.main:app --reload` 启动。数据库创建和首个管理员初始化分别由 `scripts/create_database.py`、`scripts/create_admin.py` 执行；首个管理员密码通过终端交互输入。

### 4.3 Linux 开发脚本

使用 `uv` 的 `uv pip compile pyproject.toml --python .venv/bin/python -o requirements.txt` 生成固定依赖，再用 `uv pip sync --python .venv/bin/python requirements.txt` 安装。环境配置由 `env/.env.dev` 提供并加入忽略规则；`.example` 文件只放占位值。不要把本地密码放进命令参数、样本数据或迁移文件。

每个业务模块按复杂度选择 `model.py`、`schema.py`、`router.py`、`service.py`、`repository.py`。简单模块可以省略 Repository，不必为了形式而增加空层。

---

## 5. 数据库设计：两套独立账号体系

### 5.1 设计原则

管理员与普通用户没有账号关联、转换或共享生命周期需求，因此采用两套独立数据模型：

- 管理员账号只存在于管理端账号表。
- 普通用户账号只存在于用户端账号表。
- 不设置统一 `sys_user` 作为两者的父表。
- 不设置跨体系的 `user_type` 字段。
- 两套账号可以使用相同的主键数值，但业务代码不能仅凭数字 ID 判断身份。
- 两套表可放在同一个 MySQL 数据库，也可以按部署要求拆成不同数据库。

这能避免管理员账号意外进入用户业务流程，也避免用户端认证逻辑逐渐污染管理端安全策略。

### 5.2 管理端核心表

#### `admin_account`：管理员账号

| 字段 | 类型 | 说明 |
|---|---|---|
| id | BIGINT | 主键 |
| username | VARCHAR(64) | 企业内部登录账号，唯一 |
| password_hash | VARCHAR(255) | Argon2 密码哈希 |
| email | VARCHAR(128) | 企业邮箱，可选 |
| mobile | VARCHAR(32) | 内部联系电话，可选 |
| status | TINYINT | 状态：启用、禁用、锁定 |
| password_changed_at | DATETIME | 密码修改时间 |
| last_login_at | DATETIME | 最近登录时间 |
| last_login_ip | VARCHAR(45) | 最近登录 IP |
| failed_login_count | INT | 连续失败次数 |
| locked_until | DATETIME | 锁定截止时间 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |
| deleted_at | DATETIME | 软删除时间，可选 |

建议账号名唯一，并对禁用、锁定、离职账号设置明确处理流程。管理员账号不开放普通用户式自助注册。

#### `admin_profile`：管理员资料（可选）

| 字段 | 类型 | 说明 |
|---|---|---|
| id | BIGINT | 主键 |
| admin_id | BIGINT | 关联 `admin_account.id`，唯一 |
| real_name | VARCHAR(64) | 姓名 |
| department_id | BIGINT NULL | 预留字段；第一阶段不启用部门功能 |
| position | VARCHAR(64) | 职位 |
| avatar | VARCHAR(512) | 头像 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |

第一阶段不创建部门表，也不按部门过滤管理员或业务数据；`department_id` 保持可空，仅作为后续扩展字段。

如果管理员资料很少，可以先不建此表；不要为了对称而强制创建。

### 5.3 管理端 RBAC 表

| 表名 | 用途 | 关键字段 |
|---|---|---|
| `admin_role` | 管理端角色元数据 | id、name、code、status |
| `admin_menu` | 管理端动态菜单展示数据及静态路由映射 | id、parent_id、code、name、path、icon、menu_type、is_visible、sort_order |
| `casbin_rule` | Casbin 角色关系和授权策略 | ptype、v0、v1、v2 等 |

角色编码 `admin_role.code` 必须唯一，并作为 Casbin 规则中的角色标识。管理员与角色的关联写入 `casbin_rule` 的 `g` 规则；角色 API 权限和菜单可见权限写入 `p` 规则，API 操作是 HTTP 方法，菜单操作固定为 `MENU`，菜单资源为 `/__menu__/{code}`。`casbin_rule` 是授权关系的唯一事实来源，`admin_role` 只保存角色名称、状态等管理元数据，不另设账号角色或角色权限关联表。FastAPI 路由中的管理权限依赖声明稳定编码和分组，扫描后写入资源目录 `admin_api_resources`。角色授权同时校验当前路由和目录中的有效资源。日常请求继续使用 Casbin 内存策略鉴权。账号接口维护唯一的 `g` 绑定。角色接口一次保存菜单和操作授权。停用角色会保留成员绑定、撤销成员会话，并从有效权限中排除该角色。仅允许删除无成员的普通角色，删除时清理其 `p` 策略。事务提交后发布策略版本通知；失败时不得只更新其中一处。Casbin 规则应设置适配器兼容的唯一约束，避免重复策略。

### 5.4 用户端核心表

#### `user_account`：普通用户账号

| 字段 | 类型 | 说明 |
|---|---|---|
| id | BIGINT | 主键 |
| mobile | VARCHAR(32) | 手机号，可空，按业务唯一 |
| email | VARCHAR(128) | 邮箱，可空，按业务唯一 |
| password_hash | VARCHAR(255) | 密码哈希，可空 |
| status | TINYINT | 正常、禁用、注销中等 |
| registered_at | DATETIME | 注册时间 |
| last_login_at | DATETIME | 最近登录时间 |
| last_login_ip | VARCHAR(45) | 最近登录 IP |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |
| deleted_at | DATETIME | 软删除时间，可选 |

手机号、邮箱允许为空时，应明确唯一性和空值策略。MySQL 唯一索引允许多个 NULL，但业务层仍应校验绑定流程和归属关系。

#### `user_auth_identity`：用户登录身份

普通用户可能使用手机号验证码、密码、微信等多种方式登录。建议把登录凭据与用户主体分开，避免在 `user_account` 中不断增加 `wechat_openid`、`unionid`、Apple ID 等字段。

| 字段 | 类型 | 说明 |
|---|---|---|
| id | BIGINT | 主键 |
| user_id | BIGINT | 关联 `user_account.id` |
| identity_type | VARCHAR(32) | phone、wechat、email、password 等 |
| identifier | VARCHAR(191) | 登录标识，按类型唯一 |
| credential_hash | VARCHAR(255) | 凭据哈希，非密码类可为空 |
| provider | VARCHAR(32) | 第三方提供方 |
| created_at | DATETIME | 绑定时间 |
| updated_at | DATETIME | 更新时间 |

建议建立唯一约束 `(identity_type, identifier)`，并为 `user_id` 建索引。微信登录时，`identifier` 可按提供方和 App 场景保存稳定的 OpenID 标识；如果业务需要跨应用识别同一微信用户，应谨慎使用 UnionID，并明确不同 AppID 的边界。

手机号验证码不应将验证码明文长期存入此表，应使用短时缓存或独立验证码存储，并设置频率限制和有效期。

#### `user_profile`：用户资料

| 字段 | 类型 | 说明 |
|---|---|---|
| id | BIGINT | 主键 |
| user_id | BIGINT | 关联 `user_account.id`，唯一 |
| nickname | VARCHAR(64) | 昵称 |
| avatar | VARCHAR(512) | 头像 |
| gender | TINYINT | 性别，可选 |
| birthday | DATE | 生日，可选 |
| signature | VARCHAR(255) | 个性签名 |
| created_at | DATETIME | 创建时间 |
| updated_at | DATETIME | 更新时间 |

### 5.5 两套 Token 存储

建议分表存储，生命周期和撤销策略互不影响：

| 表名 | 用途 |
|---|---|
| `admin_refresh_token` | 管理员 Refresh Token |
| `user_refresh_token` | 普通用户 Refresh Token |

建议字段：

```text
id
account_id
token_hash
token_family
expires_at
revoked_at
replaced_by_id
created_at
created_ip
```

管理员表的 `account_id` 指向 `admin_account.id`；用户表的 `account_id` 指向 `user_account.id`。

只存储 Refresh Token 哈希，不存储可直接使用的明文 Token。通过 `token_family` 支持令牌轮换与重放检测。用户退出登录、管理员强制下线、账号禁用时，应撤销对应令牌。

### 5.6 建议的完整表清单

| 表名 | 第一阶段 |
|---|---|
| `admin_account` | 必须 |
| `admin_role` | 必须 |
| `admin_menu` | 按管理端需求 |
| `casbin_rule` | 必须 |
| `admin_refresh_token` | 建议 |
| `sys_login_log` | 第一阶段必须 |
| `user_account` | 必须 |
| `user_auth_identity` | 建议，支持多登录方式时应创建 |
| `user_profile` | 建议 |
| `user_refresh_token` | 建议 |
| `sys_operation_log` | 第一阶段必须 |
| `admin_profile` | 可选 |

后续用户业务可独立增加：

```text
user_wallet
user_points
user_membership
user_address
user_follow
user_favorite
user_message
user_order
```

这些业务表只关联 `user_account.id`，不要关联管理员账号表。

---

## 6. 双认证体系设计

### 6.1 API 路由隔离

建议明确区分：

```text
/api/v1/admin/auth/login
/api/v1/admin/auth/refresh
/api/v1/admin/auth/logout
/api/v1/admin/auth/me

/api/v1/app/auth/login
/api/v1/app/auth/refresh
/api/v1/app/auth/logout
/api/v1/app/auth/me
```

用户端还可以提供：

```text
/api/v1/app/auth/phone/code
/api/v1/app/auth/wechat
/api/v1/app/auth/bind-phone
/api/v1/app/auth/unbind-identity
```

管理员端不应暴露普通用户注册接口；用户端也不应提供创建管理员账号的能力。

### 6.2 两套 JWT 必须互不接受

推荐使用不同的配置：

```dotenv
ADMIN_JWT_SECRET_KEY=独立的高强度密钥
ADMIN_JWT_ISSUER=your-service-admin
ADMIN_JWT_AUDIENCE=your-service-admin-api

USER_JWT_SECRET_KEY=另一套独立高强度密钥
USER_JWT_ISSUER=your-service-user
USER_JWT_AUDIENCE=your-service-user-api
```

如果采用非对称签名，管理端和用户端也应使用各自独立的密钥对。密钥应由部署环境 Secret 管理，不应提交到 Git。

Admin Access Token 示例：

```json
{
  "sub": "10001",
  "jti": "admin-token-unique-id",
  "token_type": "admin_access",
  "iss": "your-service-admin",
  "aud": "your-service-admin-api",
  "iat": 1797560000,
  "exp": 1797561800
}
```

User Access Token 示例：

```json
{
  "sub": "20001",
  "jti": "user-token-unique-id",
  "token_type": "user_access",
  "iss": "your-service-user",
  "aud": "your-service-user-api",
  "iat": 1797560000,
  "exp": 1797561800
}
```

以上 ID 仅为示例。两个体系的 ID 数值可能相同，因此必须结合 Token 的签发方、受众、类型和对应账号表解析，不能只依据 `sub`。

### 6.3 认证依赖分离

代码层面应明确提供：

```python
get_current_admin()
get_current_user()
```

不要提供一个同时尝试查询管理员表和用户表的 `get_current_account()`，否则容易造成身份边界模糊。

管理端路由：

```python
@router.get("/dashboard")
async def dashboard(
    current_admin=Depends(get_current_admin),
):
    return {"admin_id": current_admin.id}
```

用户端路由：

```python
@router.get("/profile")
async def profile(
    current_user=Depends(get_current_user),
):
    return {"user_id": current_user.id}
```

两个依赖分别完成：

1. 从正确的 Authorization Header 读取 Bearer Token。
2. 使用本体系的密钥和算法配置验证签名。
3. 校验 `iss`、`aud`、`exp`、`iat`。
4. 校验专属 Token 类型。
5. 查询本体系账号状态。
6. 检查账号是否禁用、锁定或注销。
7. 返回对应类型的当前身份对象。

不要把管理端 Token 作为用户端 Token 使用，也不要把用户端 Token 作为管理端 Token 使用。

### 6.4 管理员安全策略

管理员安全策略建议更严格：

- 禁止公开注册管理员。
- 由超级管理员或受控脚本创建账号。
- 强制高强度密码和密码历史策略（如业务需要）。
- 配置连续失败锁定和登录频率限制。
- 可要求 MFA/企业 SSO。
- Access Token 有效期较短。
- Refresh Token 支持轮换、撤销和设备/会话管理。
- 管理员离职或禁用时撤销全部会话。
- 记录登录、密码修改、角色变更和敏感操作审计日志。
- 高风险操作可要求重新认证。
- 支持管理员首次登录强制改密；密码重置由受授权管理员或受控恢复流程发起，并撤销既有 Refresh Token。
- MFA 作为管理员可选增强能力预留独立接口和配置，启用后恢复码需一次性使用并安全存储。
- 登录失败可结合账号、IP、设备和时间窗口识别异常；锁定策略应避免单一 IP 或账号被轻易恶意锁死。
- 统一密码策略：明文密码不记录；使用 Argon2id 等现代密码哈希，并集中配置参数；登录时支持渐进式 rehash。管理端密码至少 8 位；密码长度和常见密码拦截规则由配置定义，避免要求无意义的复杂字符组合。

### 6.5 普通用户安全策略

用户侧可按产品体验配置：

- 手机号验证码登录。
- 微信 OAuth 登录。
- 可选密码登录。
- 手机号绑定与换绑校验。
- 验证码发送频率、IP 和设备风控。
- Refresh Token 轮换。
- 设备会话管理。
- 用户注销及数据保留策略。
- 提供密码重置及必要时首次登录改密流程；重置凭据短时有效、单次消费，完成后撤销现有会话。
- Refresh Token 按设备/会话持久化，刷新时轮换并检测旧 Token 重放；检测到重放后撤销该令牌族并记录安全事件。
- 账号页支持查看并主动撤销单个或全部会话；管理员禁用、用户注销及密码重置应按策略撤销会话。

第三方登录只验证第三方身份，不应直接信任客户端提交的 OpenID。应由服务端通过微信官方流程校验授权结果，再建立或查找 `user_auth_identity`。

---

## 7. Casbin 权限设计

### 7.1 权限范围

Casbin 负责管理端角色绑定和 RBAC/API 授权，`casbin_rule` 是唯一策略存储：

- 管理员账号与角色关联，保存为 `g` 规则。
- 角色与 API 权限关联，保存为 `p` 规则。
- API 请求授权。
- 管理端菜单展示所需的授权结果。

普通用户端的“是否能查看某条订单”“是否能编辑自己的资料”等属于业务数据权限，应在 Service 层结合当前用户和资源归属判断。不要把所有业务规则都塞进管理端 RBAC。

### 7.2 RBAC 模型

`app/permissions/admin_model.conf`：

```ini
[request_definition]
r = sub, obj, act

[policy_definition]
p = sub, obj, act

[role_definition]
g = _, _

[policy_effect]
e = some(where (p.eft == allow))

[matchers]
m = g(r.sub, p.sub) && keyMatch2(r.obj, p.obj) && (r.act == p.act || p.act == "*")
```

示例策略：

```csv
g, 10001, super_admin
g, 10002, operator

p, super_admin, /api/v1/admin/*, *
p, operator, /api/v1/admin/users, GET
p, operator, /api/v1/admin/users/*, GET
```

实际生产策略应遵循最小权限原则，不建议直接给大量角色配置全路径通配权限。需要通过测试确认 `keyMatch2` 对路径参数、尾部斜杠和通配符的匹配行为。

### 7.3 权限依赖

建议封装：

```python
require_admin_permission(resource, action)
```

路由使用：

```python
@router.get(
    "/users",
    dependencies=[
        Depends(
            require_admin_permission(
                "/api/v1/admin/users",
                "GET",
            )
        )
    ],
)
async def get_users():
    ...
```

该依赖应先通过 `get_current_admin()` 完成管理员身份验证，再调用 Casbin。不要让用户端认证依赖进入管理端权限判断。

### 7.4 策略加载和多实例同步

- Enforcer 在应用生命周期中初始化。
- 启动时从 MySQL 加载策略。
- 请求时使用内存策略判断，不要每次请求都查数据库。
- 权限变更统一经过 Policy Service。
- 多 Worker/多实例部署时，通过 Redis Pub/Sub、可靠消息或版本号轮询同步策略。
- 消息通知丢失时应有重新加载或版本校验机制。
- 不要在每个请求中重新创建 Enforcer。

注意：选择 Casbin 异步 SQLAlchemy Adapter 时，应在项目初始化阶段验证当前版本与 SQLAlchemy 2.x、所选 MySQL 异步驱动的兼容性。若 Adapter 的异步能力或维护状态不满足要求，可选择自行实现适配层或采用经过验证的持久化方式，不要把同步数据库调用放进异步请求路径。

### 7.5 菜单与操作统一配置，API 独立鉴权

Ant Design Pro 的页面路由和组件保持静态配置；`admin_menu` 只存储动态导航数据。菜单 `name` 保存中文显示名称，`code` 是 Casbin 菜单授权使用的稳定编码，`path` 与前端静态路由路径对应，数据库不负责下发组件。`GET /api/v1/admin/menus/current` 根据当前管理员的角色及 Casbin `MENU` 策略返回 ProLayout 菜单树；目录在至少有一个可见子项时可以自动显示，禁用或隐藏的菜单及其子树不会返回。角色菜单授权保存在 `casbin_rule`，API 方法授权也保存在同表，但使用不同的操作标识。隐藏菜单不构成安全控制；所有敏感 API 必须独立执行后端权限校验。

---

## 8. SQLAlchemy 与数据库规范

### 8.1 Engine 与 Session

```python
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    async_sessionmaker,
    AsyncSession,
)

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_pre_ping=True,
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_timeout=30,
    pool_recycle=1800,
)

AsyncSessionFactory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)

async def get_db():
    async with AsyncSessionFactory() as session:
        yield session
```

应用关闭时调用 `await engine.dispose()`。

### 8.2 事务管理

建议由 Service 层负责业务事务边界。一个业务操作涉及多个 Repository 时，应在同一个 Session/事务中完成。

```python
async def create_record(db: AsyncSession, data):
    try:
        record = Record(**data)
        db.add(record)
        await db.flush()
        await db.refresh(record)
        await db.commit()
        return record
    except Exception:
        await db.rollback()
        raise
```

更复杂的项目可以进一步封装 Unit of Work。不要让每个 Repository 都自行 commit，否则跨 Repository 的业务原子性难以保证。

### 8.3 数据库规范

- MySQL 8.x，InnoDB，utf8mb4。
- 主键优先 BIGINT。
- MySQL DATETIME 统一保存中国标准时间（UTC+8），后端使用 `app.core.time.china_now()`，项目连接设置会话时区为 `+08:00`。
- API 返回的无偏移时间按北京时间解释，不再加 8 小时。JWT 签发和过期时间继续使用 UTC。
- 业务表统一 `created_at`、`updated_at`，按需要使用 `deleted_at`。
- 软删除仅用于需要恢复或保留审计的业务实体；唯一约束需明确如何处理已删除记录，查询默认排除软删除数据。
- 对并发编辑可能覆盖数据的实体使用 `version` 整数列实现乐观锁，更新时校验版本并在冲突时返回 409；不要无差别给所有表加锁字段。
- 唯一约束、外键和索引根据查询与一致性要求设计。
- 为高频查询字段建立索引，避免过度索引。
- 不在生产环境通过 `Base.metadata.create_all()` 升级表结构。
- 使用 Alembic 管理迁移。

### 8.4 Alembic

```bash
alembic revision --autogenerate -m "create account tables"
alembic upgrade head
alembic downgrade -1
```

迁移脚本应经过人工检查，尤其是数据类型变化、非空字段、唯一索引和大表变更。

备份至少包括数据库全量备份与恢复验证步骤，按业务恢复目标设置保留周期。发布遵循“备份 → 执行向前兼容迁移 → 部署应用 → 检查健康状态”的顺序；破坏性变更分阶段完成。开发种子数据使用稳定业务键或 upsert 保证幂等；生产种子只用于必要的基础字典，不写入默认弱口令账号。

---

## 9. 业务模块开发规范

推荐调用链：

```text
Router
  ↓
Dependency（认证、授权、数据库）
  ↓
Service（业务规则、事务）
  ↓
Repository（查询和持久化，可选）
  ↓
SQLAlchemy
  ↓
MySQL
```

### 9.1 各层职责

| 层 | 职责 |
|---|---|
| Router | 路由、参数接收、调用 Service |
| Dependency | 身份认证、权限校验、依赖注入 |
| Schema | 请求和响应数据结构 |
| Service | 业务逻辑、事务、跨表协调 |
| Repository | 可复用数据库查询 |
| Model | ORM 表结构 |

### 9.2 统一分页

请求：

```json
{
  "page": 1,
  "page_size": 20
}
```

响应：

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "items": [],
    "total": 100,
    "page": 1,
    "page_size": 20
  }
}
```

默认每页 20 条，最大 100 条。超大数据量列表可考虑游标分页。

排序字段必须由 API 显式白名单映射到 ORM 列，禁止把用户输入直接拼接为 SQL 标识符；排序方向只接受 `asc` / `desc`。列表查询需设置最大页大小和合理查询超时，并记录慢查询指标。

### 9.3 统一响应与 HTTP 状态码

建议统一业务响应结构，但仍正确使用 HTTP 状态码：

- 200：请求成功。
- 201：资源创建成功。
- 204：成功且无响应体。
- 400：业务请求不满足条件。
- 401：未认证或 Token 无效。
- 403：已认证但无权限。
- 404：资源不存在。
- 409：资源冲突。
- 422：参数校验失败。
- 500：服务器内部错误。

示例：

```json
{
  "code": 200,
  "message": "success",
  "data": {}
}
```

不要把所有业务失败都返回 HTTP 200。生产环境不向客户端暴露 SQL、堆栈、密钥或内部路径。

---

## 10. 配置管理

`env/.env.dev.example`（测试和生产环境使用各自独立文件）：

```dotenv
APP_NAME=FastAPI Template
ENVIRONMENT=dev
DEBUG=true
API_PREFIX=/api/v1

DATABASE_HOST=127.0.0.1
DATABASE_PORT=3306
DATABASE_USER=root
DATABASE_PASSWORD=replace-with-local-mysql-password
DATABASE_NAME=app_db
# 配置层由 DATABASE_* 组装 SQLAlchemy 异步连接 URL，不另设 DATABASE_URL
DB_POOL_SIZE=10
DB_MAX_OVERFLOW=20

ADMIN_JWT_SECRET_KEY=replace-with-admin-secret
ADMIN_JWT_ALGORITHM=HS256
ADMIN_JWT_ISSUER=your-service-admin
ADMIN_JWT_AUDIENCE=your-service-admin-api
ADMIN_ACCESS_TOKEN_MINUTES=15
ADMIN_REFRESH_TOKEN_DAYS=1

USER_JWT_SECRET_KEY=replace-with-user-secret
USER_JWT_ALGORITHM=HS256
USER_JWT_ISSUER=your-service-user
USER_JWT_AUDIENCE=your-service-user-api
USER_ACCESS_TOKEN_MINUTES=30
USER_REFRESH_TOKEN_DAYS=7
USER_REGISTRATION_ENABLED=false

# Redis 为必需基础设施
REDIS_URL=redis://127.0.0.1:6379/0
CORS_ORIGINS=["http://localhost:5096","http://127.0.0.1:5096"]
LOG_LEVEL=INFO
```

上述 Token 有效期是示例起点，不是强制标准。管理员与普通用户应分别根据风险和产品体验确定。

使用 Pydantic Settings 加载配置。生产环境关闭 DEBUG，密钥由 Secret 管理，不提交 `.env`。
设置加载层应将上述 `DATABASE_*` 配置组装为 SQLAlchemy 异步连接 URL；本地脚本与应用共享同一环境文件和变量名。环境文件不得提交真实密钥。

---

## 11. 异常、日志和审计

### 11.1 异常分类

| 异常 | HTTP 状态码 | 场景 |
|---|---:|---|
| AuthenticationError | 401 | 未登录、Token 无效 |
| PermissionDeniedError | 403 | 权限不足 |
| NotFoundError | 404 | 资源不存在 |
| ConflictError | 409 | 唯一键或状态冲突 |
| BusinessError | 400 | 业务规则不满足 |
| ValidationError | 422 | 参数校验失败 |
| InternalError | 500 | 未处理的内部异常 |

由全局异常处理器统一处理，不要在每个 Router 中重复 try/except。

### 11.2 日志分类与审计持久化

- **运行日志**：`access.log` 记录请求路径、方法、状态码、耗时和 Request ID；`error.log` 记录异常和堆栈。写入文件或集中日志系统，不把所有 HTTP 请求塞进 MySQL。
- **登录日志**：写入 MySQL `sys_login_log`，覆盖管理员及普通用户的登录成功/失败、退出和 Token 刷新事件。
- **操作日志**：写入 MySQL `sys_operation_log`，记录重要业务行为和安全审计事件，不等同于全量请求日志。

两张审计表通过 `account_type`（`admin` / `user`）区分身份来源，并保存账号 ID 与用户名快照。登录失败时即使账号不存在也记录提交的登录标识；密码、完整 JWT、Refresh Token、短信验证码及第三方敏感凭据不得写入日志。请求参数仅保存经过筛选和脱敏的摘要。

`sys_login_log` 建议包含：`id`、`account_type`、`account_id`（未知账号可为空）、`username`、`login_type`、`event_type`、`status`、`fail_reason`、`ip`、`user_agent`、可选 `device_id`、`created_at`。

`sys_operation_log` 建议包含：`id`、`account_type`、`account_id`、`username`、`module`、`operation`、`description`、`request_method`、`request_path`、脱敏后的 `request_params`（JSON）、`response_status`、`ip`、`user_agent`、`duration`、`result`、`error_message`、`created_at`。使用 BIGINT 主键、DATETIME 时间，并为时间及 `(account_type, account_id, created_at)` 建索引。

在 `system_log` 模块中提供 Model、Schema、Service、Repository 和受权限保护的管理端查询 Router。Middleware 提供 Request ID、IP、耗时、状态码等通用上下文；认证 Service 记录登录事件；关键业务 Service 显式记录操作事件，尤其是权限变更、删除、密码修改及资金/订单操作。普通查询无需一概记录为操作审计。

普通审计事件可通过独立 `AsyncSession` 写入，避免与业务 Session 共用事务；允许短暂延迟或按策略降级。登录失败应尽量可靠记录。权限变更及资金、订单等要求与业务结果一致的关键审计事件，应在业务事务中同时写入 Outbox，再由消费者投递到审计表，避免“业务成功但日志丢失”或反向不一致。消费者写入需幂等；不可用无人监管的 `asyncio.create_task()` 保证关键日志投递。初期可由数据库轮询 Outbox，吞吐量增长后再采用 Redis Stream/消息队列和批量写入。审计数据库不可用时，关键审计业务应失败关闭或保持待处理状态，不应静默放行。

日志查询 API 可采用 `/api/v1/admin/logs/login`、`/api/v1/admin/logs/operation` 及对应详情路由，仅授予具备审计权限的管理员访问；查询必须分页。制定保留周期、归档和清理任务，按数据增长评估按月分区或独立日志库。

---

## 12. 生产安全基线

模板默认启用以下安全约束，具体阈值通过环境配置调整：

- 生产环境关闭 DEBUG，密钥、数据库密码和第三方凭据只从部署 Secret 注入；`.env` 不提交版本控制。
- 服务仅信任明确配置的反向代理网段读取 `X-Forwarded-For` / `X-Forwarded-Proto`；不能无条件信任客户端传入的转发头。
- 配置 CORS 来源白名单；限制请求体大小、上传文件大小与类型，并为外部 HTTP/数据库操作设置超时。
- 为登录、验证码、密码重置等入口设置按 IP 与账号标识组合的限流；管理端写操作可采用更严格的限额。
- 密码重置令牌和验证码应短时有效、单次使用并安全存储；高风险管理员操作预留 MFA 扩展点。
- 上传文件默认存于对象存储或非公开目录，通过授权接口下载；文件名使用服务端生成值，禁止信任路径和 MIME 声明。
- 对日志、响应、导出和异常统一执行敏感字段脱敏；数据导出需单独授权并记录审计事件。
- 提供数据库备份与恢复演练流程；迁移前备份，先应用向前兼容的迁移再发布应用，避免不可逆 Schema 变更与代码发布捆绑。

### 12.1 发布安全检查

每次生产发布前确认：配置与 Secret 来源正确、DEBUG 关闭、迁移已人工审阅、备份可用、健康检查通过、管理员初始化凭据已修改、危险 CLI 命令不可在 prod 执行、依赖锁文件已提交。回滚需同时考虑应用版本和数据库迁移兼容性。

## 13. 健康检查与可观测性

- `/health/live` 仅报告进程是否存活，不依赖外部服务，供容器存活探针使用。
- `/health/ready` 检查服务是否完成启动，并探测 MySQL、Redis；任一必需依赖不可用时返回非成功状态，供流量就绪探针使用。
- 健康接口不返回连接串、异常堆栈或凭据。探测超时应短且有界。
- 结构化日志至少包含时间、级别、环境、服务名、Request ID；请求日志记录方法、路由模板、状态码、耗时。异常记录堆栈但不泄露敏感参数。
- 统一在 Middleware 创建/透传 Request ID，并在响应头返回；后台任务需把任务 ID 与触发请求 ID 关联。
- 提供可选指标导出接口，关注请求量、错误率、延迟分位数、数据库连接池等待/溢出、任务队列积压。指标标签不得使用用户 ID、完整 URL 等高基数字段。
- 错误告警、日志和指标后端保持可替换；基础模板不强制绑定某家 SaaS。

## 14. 后台任务与通知扩展

在 `app/modules/` 内定义 `tasking` 与 `notification` 等基础模块接口，默认同步请求路径不直接承载耗时任务。任务执行器可以先用轻量本地实现，规模需要时接入 Celery/Redis 等队列；业务 Service 依赖任务接口，不直接耦合具体队列客户端。

任务至少定义唯一 ID、状态、重试次数、超时、幂等键、创建/开始/结束时间及错误摘要。重试需区分可重试与永久失败，任务处理器必须幂等。需可靠投递的业务事件使用事务 Outbox 或等价机制，不能仅依赖进程内后台任务。

通知模块定义邮件、短信等发送接口及供应商适配器；凭据来自 Secret，失败有超时、有限重试和脱敏日志。验证码类通知要限制频率、有效期和使用次数。

对象存储同样通过 `StorageBackend` 接口抽象上传、删除、签名下载 URL 和元数据查询；本地文件系统仅作为开发适配器，生产可接入 S3 兼容或云厂商实现。模块不暴露供应商 SDK 类型，存储桶保持私有，下载 URL 有短时效并由业务权限校验后签发。外部服务接口统一定义超时、错误映射、重试边界、健康探测和指标，适配器可按配置替换。

## 15. 性能、并发与扩展

Redis 是所有环境的必需基础设施，应用启动和就绪检查都必须验证 Redis 可用。Redis 中断时，缓存读取可按明确策略回源数据库；登录限流、跨实例策略通知等安全能力无法执行时应失败关闭；依赖 Redis 的任务不得假报成功，应拒绝新任务或持久化待处理事件。各功能仍需定义自身的降级策略，不能把 Redis 故障静默处理。

### 15.1 连接池估算

单个 Engine 的理论连接上限约为：

```text
pool_size + max_overflow
```

如果部署 4 个 Worker，每个 Worker 配置 `pool_size=10`、`max_overflow=20`，理论上最多可能产生：

```text
4 × (10 + 20) = 120 个连接
```

因此必须结合 MySQL `max_connections`、实例内其他应用和实际并发情况设置，不能只看单个 Worker 的配置。

### 15.2 优化重点

| 位置 | 优化方式 |
|---|---|
| SQLAlchemy | 异步连接池、避免 N+1 |
| MySQL | 索引、慢 SQL 分析、合理事务 |
| API | 分页、批量查询、限制请求体 |
| Casbin | Enforcer 常驻内存 |
| JWT | 本地验签，避免每次查 Token 表 |
| Redis | 缓存热点数据、限流和策略通知 |
| Worker | 按 CPU、内存和连接预算配置 |
| 日志 | 结构化、避免同步阻塞 IO |

### 15.3 关键安全和并发问题

- 每请求独立 Session。
- 关键更新使用乐观锁或行锁。
- 资金、订单等业务设计幂等键。
- Refresh Token 轮换需要事务和并发重放检测。
- 管理员禁用、密码重置、强制下线应能撤销会话。
- 多 Worker 下 Casbin 策略需要同步。
- 不能只依赖 JWT 长有效期内的身份声明；对账号状态、封禁和高风险操作设计必要的实时检查。

---

## 16. 本地开发依赖

本项目直接连接本机 MySQL 和 Redis，不使用 Docker 创建或启动这两个服务。MySQL 默认连接 `127.0.0.1:3306`，Redis 默认连接 `127.0.0.1:6379`；连接地址和认证参数由 `env/.env.dev` 配置。Redis 是必需依赖，服务启动和 `/health/ready` 都会检查 Redis。

本地使用 Python 3.12（最低 3.12.15）和项目内 `.venv`。先由本机已有的服务管理方式启动 MySQL、Redis，再使用 `scripts/create_database.py` 创建配置指定的数据库、通过 Alembic 初始化表。`create_database.py` 只创建数据库，不会启动或重置现有服务和数据。

本地环境文件 `env/.env.dev` 不提交版本控制；示例文件 `env/.env.dev.example` 不包含真实密码。生产环境使用独立数据库账号、Secret、私有网络、持久化备份和恢复演练。

---

## 17. 依赖安装建议

在 `backend/` 下用 uv 创建虚拟环境并安装 `requirements.txt` 锁定的依赖：

```bash
uv venv --managed-python
./run.sh sync
```

Casbin 策略通过异步 SQLAlchemy 查询载入同步内存 Enforcer，不在 FastAPI 请求路径中调用同步数据库 Adapter。升级依赖后重新生成并审阅 `requirements.txt`。

---

## 18. 测试体系

### 18.1 必须覆盖的认证测试

| 测试场景 | 预期 |
|---|---|
| 无 Token 访问管理端接口 | 401 |
| 用户 Token 访问管理端接口 | 401 |
| 管理员 Token 访问用户端接口 | 401 |
| 管理员 Token 签名错误 | 401 |
| 用户 Token 签名错误 | 401 |
| Token 过期 | 401 |
| 账号被禁用 | 拒绝访问 |
| Refresh Token 已撤销 | 拒绝刷新 |
| Refresh Token 重复使用 | 拒绝并按策略撤销令牌族 |
| 管理员无对应 Casbin 权限 | 403 |
| 管理员有对应权限 | 正常访问 |
| 普通用户访问他人私有资源 | 业务层拒绝 |

**双体系互相拒绝的测试是本架构的关键验收项。**

### 18.2 压测指标

使用 Locust 或 k6，分别测试：

- 管理员登录和管理 API。
- 普通用户登录、刷新和用户 API。
- 纯 JWT 验签开销。
- Casbin 权限判断开销。
- MySQL 查询和写入。
- 并发连接池等待。
- P95/P99 延迟、吞吐量、错误率。
- CPU、内存、MySQL 活跃连接和慢查询。

不要只用一个“总 QPS”评价系统，应区分认证、授权、读、写和复杂业务接口。

---

## 19. 实施顺序与验收标准

### 第一阶段：工程基础

- [ ] FastAPI 项目骨架
- [ ] 配置管理
- [ ] SQLAlchemy 异步连接
- [ ] MySQL 与 Alembic
- [ ] 必需 Redis 连接与健康检查
- [ ] `sys_login_log`、`sys_operation_log` 表迁移及基础写入接口
- [ ] 统一响应与异常
- [ ] 日志和 Request ID
- [ ] 本地 Python 3.12（最低 3.12.15）、MySQL 和 Redis 开发环境

验收：应用可启动，能完成数据库迁移和基础健康检查。

### 第二阶段：双账号体系与认证安全

- [ ] `admin_account`
- [ ] `user_account`
- [ ] `user_auth_identity`
- [ ] 两套资料表
- [ ] 两套登录 API
- [ ] 两套 JWT 配置
- [ ] 两套 Refresh Token 存储
- [ ] 两套认证 Dependency
- [ ] 登录限流、锁定和撤销
- [ ] 密码重置、首次登录改密、密码策略与渐进式哈希升级
- [ ] Refresh Token 轮换、重放检测、会话查看和主动撤销
- [ ] MFA 扩展接口、验证码策略与异常登录事件

验收：管理员 Token 和用户 Token 不能跨端访问；两个体系可独立登录、刷新、退出和禁用；重置和重放检测能撤销相应会话。

### 第三阶段：管理端 RBAC

- [ ] 角色管理
- [ ] 基于 `casbin_rule` 的角色绑定（`g` 规则）与 API 授权（`p` 规则）管理
- [ ] Casbin 模型与 Adapter
- [ ] API 权限 Dependency
- [ ] 菜单权限数据
- [ ] 多 Worker 策略同步

验收：角色授权生效，撤权可及时同步，未授权 API 返回 403。

### 第四阶段：通用业务能力

- [ ] CRUD 规范
- [ ] 分页组件
- [ ] 文件上传
- [ ] Redis 缓存
- [ ] 操作日志
- [ ] 软删除
- [ ] 业务幂等能力
- [ ] 时区、软删除和乐观锁规范
- [ ] 分页排序白名单与慢查询观测
- [ ] 幂等种子数据和生产危险命令保护

### 第五阶段：测试和部署

- [ ] 单元测试
- [ ] API 集成测试
- [ ] 双体系隔离测试
- [ ] 权限测试
- [ ] 并发压测
- [ ] 生产 Docker 配置
- [ ] Nginx/HTTPS
- [ ] 备份和监控
- [ ] CI 检查（格式、Lint、类型、测试、迁移审阅提醒）
- [ ] 生产安全配置和发布检查清单
- [ ] 存活/就绪探针及结构化日志、Request ID
- [ ] 备份恢复演练及回滚预案

### 第六阶段：可选通用扩展

- [ ] 后台任务接口、幂等/重试/超时约定及队列适配器
- [ ] 通知接口及邮件/短信供应商适配器
- [ ] 对象存储接口及本地/云端适配器
- [ ] 指标导出与告警接入
- [ ] 定时任务按需启用及调度器适配

验收：核心 API 不依赖具体任务队列或通知供应商；任务可追踪、可重试且幂等，健康探针能区分存活与依赖就绪，发布流程可检查并可恢复。

---

## 20. 最终架构结论

推荐最终采用：

```text
FastAPI
├── Admin API
│   ├── Admin Authentication
│   │   ├── admin_account
│   │   ├── admin_refresh_token
│   │   └── Admin JWT
│   ├── Admin Authorization
│   │   ├── admin_role (metadata)
│   │   ├── casbin_rule (g/p policy source of truth)
│   │   └── Casbin
│   └── Admin Business Modules
│
├── User API
│   ├── User Authentication
│   │   ├── user_account
│   │   ├── user_auth_identity
│   │   ├── user_refresh_token
│   │   └── User JWT
│   └── User Business Modules
│
└── Shared Infrastructure
    ├── SQLAlchemy 2.x Async
    ├── MySQL
    ├── Redis
    ├── Pydantic
    ├── Logging
    ├── Exception Handling
    └── Alembic
```

### 最终原则

1. **账号彻底分离**：管理员和普通用户不共享账号表，不建立隐式账号关联。
2. **认证彻底分离**：两套登录入口、Token 密钥/受众、刷新令牌、会话撤销和安全策略。
3. **授权按场景设计**：管理端用 Casbin RBAC；用户端资源归属和业务权限在业务层校验。
4. **基础设施适度复用**：数据库连接、配置、日志、异常、JWT 工具函数可以复用，但不能复用身份上下文。
5. **模块化单体优先**：先保持一个代码仓库和清晰模块边界，未来有独立部署或安全隔离需求时再拆分服务。

这套设计适合管理员与终端用户长期独立演进的业务平台，也能避免未来用户业务扩张时，管理端账号模型成为架构负担。

---

## 21. 参考资料

### 用户提供的参考文章

- [参考文章一：微信公众号](https://mp.weixin.qq.com/s/bGfWytOZ9qb8L1WsU8f2VQ)
- [参考文章二：微信公众号](https://mp.weixin.qq.com/s/1UqGDM5wALXwNZeLxUz63A)

> 注：需要结合两篇文章的正文进一步核对具体实现细节；本方案依据明确的技术需求和通用架构原则整理，并未声称逐段复刻文章内容。

### 官方技术文档

- [FastAPI](https://fastapi.tiangolo.com/)
- [SQLAlchemy 2.x](https://docs.sqlalchemy.org/en/20/)
- [Alembic](https://alembic.sqlalchemy.org/)
- [PyCasbin](https://github.com/pycasbin/casbin)
- [Casbin Python Async SQLAlchemy Adapter](https://github.com/apache/casbin-python-async-sqlalchemy-adapter)
- [PyJWT](https://pyjwt.readthedocs.io/en/stable/)
- [Pydantic](https://docs.pydantic.dev/latest/)
- [Redis](https://redis.io/docs/latest/)
