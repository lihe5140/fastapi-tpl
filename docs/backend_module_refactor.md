# 后端模块架构调整方案

**状态**　已在开发分支实施。重构前基线为 Git `6739f76`。本方案适用于单企业模板，保持模块化单体、两套账号体系和现有 API 契约。配套[逐接口迁移对照表](backend_route_inventory.md)列出全部 112 个 HTTP 操作的归属。

## 1. 设计决策

**先确定权限编码，再确定管理端目录。** 既有权限编码是稳定标识，Python 包名跟随编码调整。运行时继续从处理函数直接声明的 `AdminPermission` 读取编码，禁止从文件路径反向生成编码。目录规范通过静态检查及路由归属测试落实。

这条规则对管理端有权限的接口约束最强。客户端、公开接口及共享服务按实际职责组织，不创建虚构的权限码。用户管理页面、菜单、权限目录及 Casbin 授权各有独立标识，保留原值。

| 维度 | 示例一 | 示例二 | 调整原则 |
| --- | --- | --- | --- |
| 管理权限 | `system.account.list` | `user.account.list` | 原样保留 |
| 管理端目录 | `admin/system/account/` | `admin/user/account/` | 按权限前缀调整 |
| 权限目录 module | `system` | `user` | 继续取编码首段 |
| 菜单编码 | `system.accounts` | `users.accounts` | 保留菜单与角色动作映射 |
| 管理 HTTP 路径 | `/api/v1/admin/accounts` | `/api/v1/admin/users` | 保留方法、路径、参数和响应 |
| 登录主体 | 管理员 | 管理员 | `user` 表示被管理的业务对象 |

### 1.1 映射规则

1. `admin/` 表示调用端，不计入权限码。取最后一段作为动作，按已登记的业务前缀确定包。常规三段码 `system.role.list` 落在 `admin/system/role/`。动作对应处理函数，不为 list、create 等动作各建目录。
2. 两段码保留实际拼写和单复数。`assets.create` 属于 `admin/assets/`，`files.upload` 属于 `admin/files/`。不增加 `system` 前缀。
3. 多段码按业务边界收拢。`system.config.mail.test` 落在 `admin/system/config/mail.py`，其他配置组沿用注册表动态生成接口。`dict.type.create` 和 `dict.item.update` 属于 `admin/dict/`，可分别用 `type.py`、`item.py` 分文件。保障 `dict.types`、`dict.items` 和查询接口仍有统一归属。
4. 新业务先登记权限前缀和菜单动作，再建包。检查器按点分段做最长前缀匹配，未知前缀必须显式登记。只有具有独立模型、权限和生命周期的子域才需要独立包。不能用截断固定段数或去掉最后一段的方式机械生成所有目录。
5. 保留跨模块组合授权。例如账号新增依赖 `system.role.options`，分配部门依赖 `system.department.assign`，资产字典操作依赖 `dict.options` 和 `dict.batch`。接口归属跟随权限码，动作定义留在使用该能力的菜单模块。

### 1.2 现状与目标对照

只读加载应用并对照 OpenAPI，共 84 个路径、112 个 HTTP 操作。权限目录有 89 条，首段统计为 system 55、user 12、dict 10、files 10、assets 2。下表的目标相对 `backend/app/modules/admin/`，数量仅统计直接声明权限的操作。

| 权限前缀 | 数量 | 现有模块 | 目标目录 | 主要职责 |
| --- | ---: | --- | --- | --- |
| `system.auth` | 2 | admin_auth | system/auth | me、logout，以及同域的登录、刷新、个人中心 |
| `system.account` | 7 | admin_account | system/account | 管理员账号、状态、重置密码、会话 |
| `system.department` | 7 | admin_department | system/department | 部门、候选负责人、分配选项 |
| `system.menu` | 5 | admin_menu | system/menu | 菜单维护和当前菜单树 |
| `system.role` | 7 | admin_policy | system/role | 角色、可分配角色、授权树 |
| `system.policy` | 4 | admin_policy | system/policy | 策略查询、资源目录、关联角色、同步 |
| `system.config` | 21 | system_config、mail | system/config | 分组、历史、六组读写重置、测试邮件 |
| `system.log` | 2 | system_log | system/log | 登录与操作日志查询 |
| `user.account` | 12 | user_management | user/account | 后台管理客户端账号、资料、身份、会话 |
| `dict` | 10 | system_dict | dict | 类型、字典项、单项及批量查询 |
| `files` | 10 | files | files | 本人文件、回收站、上传、下载及引用 |
| `assets` | 2 | asset | assets | 资产示例业务 |

## 2. 目标目录和职责

下列为目标结构。保留已有的 router、service、schemas、models、permissions 写法，按需创建文件。示意图省略包初始化及未变动文件。

```text
backend/app/
├── api/v1/
│   ├── router.py                  # 版本和端前缀、健康检查
│   ├── admin.py                   # 管理端路由汇总
│   ├── app.py                     # 客户端路由汇总
│   ├── public.py                  # 公开配置薄路由
│   └── health.py                  # 保留 /health/live 和 /health/ready
├── modules/
│   ├── admin/
│   │   ├── system/
│   │   │   ├── auth/              # 管理员身份校验、登录、资料
│   │   │   ├── account/           # 管理员账号与资料模型
│   │   │   ├── department/
│   │   │   ├── menu/
│   │   │   ├── role/
│   │   │   ├── policy/            # Casbin、权限目录、授权边界
│   │   │   ├── config/            # 包括 mail.py 测试邮件接口
│   │   │   └── log/
│   │   ├── user/account/          # 操作客户端账号的管理端接口
│   │   ├── dict/
│   │   ├── files/
│   │   └── assets/
│   ├── app/
│   │   └── auth/                  # 注册、登录、本人资料及头像
│   └── shared/
│       ├── user/account/          # 用户、身份、资料、凭据与头像业务
│       ├── files/                 # 存储记录、文件引用、内容校验
│       ├── config/                # 配置定义、运行时读取、公开投影
│       ├── dict/                  # 字典模型与读取
│       ├── log/                   # 日志模型与写入
│       ├── mail/                  # 邮件参数、凭据处理、发送
│       └── session/               # 通用令牌结构和会话算法
├── core/                          # JWT、哈希、限流、时钟及环境配置
├── database/                      # Base、会话及模型装配
├── infrastructure/storage/        # 存储驱动与工厂
├── permissions/admin_model.conf   # 现有 Casbin 模型
└── main.py                        # 应用装配和生命周期
```

共享层只镜像有复用价值的业务名。选择 `shared/user/account` 与 `admin/user/account` 对应；配置和日志分别用 `shared/config`、`shared/log`。不为共享服务复制管理端的整棵权限树，也不把 `shared` 设为权限前缀。微信、会员、云厂商等未来功能按实际需求增加。

### 2.1 路由装配

| 文件 | 负责挂载 | 约束 |
| --- | --- | --- |
| `api/v1/router.py` | 端前缀 `/api/v1/admin`、`/api/v1/app`、`/api/v1/public` 和无版本前缀的健康检查 | 只做汇总，不统一添加登录依赖 |
| `api/v1/admin.py` | 管理端各领域 router | 按现有静态路径和参数路径优先级注册 |
| `api/v1/app.py` | 客户端 auth 和 profile 两个 router | 保留独立的用户令牌与强制改密边界 |
| `api/v1/public.py` | `GET /settings` | 只调用共享配置的公开读取函数 |
| 业务 router | 例如 `/accounts`、`/roles`、`/settings/groups` | 不重复添加版本或端前缀 |

当前多个 router 已自带 `/admin` 或 `/app`。先在汇总层保持原有路径组合，再按端切换前缀所有权。同一请求路径只能被注册一次。若按单模块逐个移动，临时并存旧、新两组挂载，新组接收已去除端前缀的模块，旧组保留原前缀。最后一个模块切换后删除旧组。避免重复前缀、额外尾斜杠和重定向。

未进入权限目录的 23 个操作也必须单独核对。管理员登录和令牌刷新、客户端注册与登录各有条件。管理员个人资料、头像和当前菜单需要管理员身份。客户端改密期间仅允许本人信息、改密和退出，业务资料接口继续限制访问。检查强制改密白名单、头像 URL 常量、前端路径校验和路由匹配顺序。

### 2.2 模型所有权与授权聚合

| 目标包 | 负责的持久化模型 |
| --- | --- |
| admin/system/account | AdminAccount、AdminProfile |
| admin/system/auth | AdminRefreshToken |
| admin/system/department | Department |
| admin/system/menu | AdminMenu |
| admin/system/role | AdminRole |
| admin/system/policy | AdminApiResource、CasbinRule、PolicyRevision |
| admin/assets | Asset |
| shared/user/account | UserAccount、UserProfile、UserAuthIdentity、UserRefreshToken |
| shared/config | ConfigValue、ConfigRevision、ConfigHistory |
| shared/dict | DictType、DictItem |
| shared/files | StoredFile、FileReference |
| shared/log | LoginLog、OperationLog |

每个模型只能定义一次。模型物理拆分可以晚于路由迁移。过渡期如需兼容旧导入，只重导出同一个类，在调用方全部迁移后删除兼容文件。`database/models.py` 统一导入模型，业务模块从定义处导入，避免反向依赖注册入口。同步核对 Alembic、初始化脚本、测试、后台任务和启动入口的导入路径。保留表名、约束、索引、默认值、注释及历史迁移链。

将原 `admin_policy` 按职责拆开。角色的分页、详情、选项、保存、授权树及删除迁到 `system/role`。策略范围计算、菜单与 API 授权转换、策略版本、资源发现、依赖及 enforcer 留在 `system/policy`。角色写操作继续调用授权服务，在同一事务中保存角色、权限、操作日志和版本变化，提交后重载并发布通知。

各管理模块的 `permissions.py` 只声明动作及所需编码。由 `admin/permissions.py` 汇总 ACTIONS、BASE_APIS、PROTECTED_CATALOGS。聚合时拒绝重复菜单键。聚合器只导入声明，不加载路由或业务服务。保留 `system.auth.me`、`system.auth.logout` 基础权限，保持角色授权树的隐含查看、前置操作、不可授权范围及超级管理员保护。权限依赖直接声明在处理函数上，全应用只保留一个 AdminPermission 类，防止重构后类型判断失效。

## 3. 跨端依赖和运行时行为

### 3.1 依赖约束

- `admin` 与 `app` 都可调用 `shared`。禁止两个端直接相互导入。跨端相同业务通过共享服务复用。
- `shared` 不导入两端的 router、登录依赖、管理员模型或 Casbin。调用方传入已校验的上下文、主体标识及业务参数。共享层仍要校验文件归属、引用关系和数据一致性。
- `core` 不读取业务模块。运行时配置的装配放在上层。数据库集中模型注册、API 汇总和应用启动是明确的装配入口。
- 管理端内的 `auth` 依赖角色有效性检查时只引入独立的 membership 查询模块；权限依赖可以引用 CurrentAdmin，membership 不得反向导入权限依赖。包初始化文件不执行隐式路由注册。
- 保留存储驱动位于 infrastructure。只有管理端使用的资产业务先放 `admin/assets`。出现第二个实际调用端后再提取公共业务。

### 3.2 配置、公开接口、限流和邮件

配置读取链路固定为 `api/v1/public.py → shared/config/public.py → shared/config/service.py`。公开入口只读取 BASIC。明确允许返回 system_name、login_title、login_description、footer_enabled、copyright、icp_number、police_number。以独立的输出白名单隔离后续内部字段，迁移期保持原响应字段、默认值及 OpenAPI 引用兼容，禁止导入管理端配置服务。

共享层负责配置模型、分组注册、版本读取、覆盖值、环境默认值和缓存。管理员的修改、重置、历史查询、审计及写入权限放在 `admin/system/config`。保留 basic、security、user、upload、mail、log 六组动态注册。测试邮件归入 `system.config.mail.test`，管理端读取已保存的有效参数后调用 `shared/mail`。邮件参数定义及密钥处理由共享邮件模块维护，不能反向导入配置注册表或读取管理端对象。保持邮件敏感配置不进入普通 Redis 配置缓存。

**每个需要限流的请求读取一次安全配置。** 管理员登录和改密、客户端注册、登录和改密继续按原条件限流。由请求依赖获取 Security，同一次请求将解析结果传给核心限流函数及管理员登录失败锁定逻辑。保留原校验顺序、限流键、成功清理、异常响应和已有窗口 TTL。

每次读取先查数据库 revision。版本为零时沿用环境默认值，其他版本按数据库名、分组和版本读取 Redis，未命中回源，旧缓存按现有 300 秒 TTL 过期。配置提交后，能读到新版本的下一次请求使用新阈值。已有计数器保持原 TTL，下一窗口使用新时长。无需启动时固定阈值或引入新的订阅机制。配置缓存回源不改变 Redis 作为限流依赖的要求。

### 3.3 用户、会话、文件与审计

- `shared/user/account` 负责创建账号、登录身份唯一性、资料维护、凭据更新、脱敏与头像引用。`admin/user/account` 判断管理员权限及审计，`app/auth` 判断本人身份、注册开关和改密条件。后台创建账号不签发用户令牌。
- `shared/session` 提取 Bearer 方案、通用请求响应结构、刷新令牌轮换、重放检测、撤销及会话版本递增。两端显式提供各自令牌模型、签发配置和账号有效性检查。共享层不按端导入管理员角色逻辑。保持 JWT 密钥、issuer、audience、声明、令牌表、账号锁先于令牌锁的顺序及失效语义。
- `shared/files` 按所有者类型和 ID 管理文件，保留上传限制、内容校验、格式转换、文件引用、回滚清理和私有读取。管理端负责授权，客户端只允许本人头像。已存头像地址不随包名改变。
- `shared/log` 负责记录事件，改用明确的操作者字段接收身份。管理端日志查询归 `system.log`，单个客户端用户的登录记录归 `user.account.logs`。后者继续按用户类型及用户 ID 双重过滤。保留原审计模块标识、脱敏规则和事务边界。

## 4. 重构前必须建立的保护机制

### 4.1 现有行为与风险

`discover_resources` 读取直接依赖的 code 和 group，按最终路由的 path_format 与 HTTP 方法记录资源。module 来自 code 的首段。包路径不参与授权。API 的 Casbin p 规则依次记录角色、经 keymatch_path 转换的路径、方法；菜单规则的动作是 MENU；g 规则绑定管理员和角色。目录调整不要求修改 v1 或 v2。

同步按编码比较现有资源。编码缺失时资源退役，同编码改路径或方法时资源更新，两者都可能触发原普通角色 API 授权清理。仅修改参数名、增删尾斜杠也必须拦截。原路径换编码还可能触发方法和路径唯一约束冲突。已有授权一旦被删除，回退源码不会自动恢复它们。

**重构前的 `scripts/sync_resources.py` 固定执行写入式同步，不接受只读参数。不要直接加上 `--check-only` 试运行。** 旧版底层 check_only 在计算授权影响前返回，无法据此证明预计撤销为零。开发环境启动默认自动同步，保存文件引起的热重载也可能写库。

### 4.2 先交付保护工具，再搬迁模块

以下命令适用于已包含本次改动的版本。旧版应先检查脚本实现，避免向忽略参数的旧脚本传入只读参数。

| 检查入口 | 行为 |
| --- | --- |
| `./run.sh check-resources` | 仅检查，向下传递只读参数 |
| `uv run --no-sync python -m scripts.sync_resources --check-only` | 读取资源及授权，输出逐项原因和统计，存在差异或读取失败均返回非零 |
| `PERMISSION_RESOURCE_SYNC_MODE=check` | 明确禁止开发环境启动时自动同步，检测到差异时中止启动 |

保留原有显式同步入口。未设置模式时兼容原有开发与非开发默认值，非开发环境不得因新增开关自动写入。脚本解析参数后再进入同步流程，未知参数应立即报错。重构前先隔离或停止指向原开发库的热重载实例，保护机制生效前不得移动路由。检查过程只构造应用和读取路由，不触发应用启动写入，优先使用只读连接。

把差异计算和执行写入分离。检查与正式同步复用比对逻辑，分别列出新增、更新、失效、重新激活、编码与路由冲突。按旧方法和转换后的旧路径统计将受影响的普通角色授权，排除 MENU 与超级管理员，按规则主键去重。只读检查禁止写入、加写锁、记业务审计、递增策略版本或发布 Redis 通知。可用隔离库构造变更样本，验证预计撤销数量与真实同步一致。

### 4.3 两份独立基线

| 基线 | 必须保存的内容 | 判断标准 |
| --- | --- | --- |
| 重构前代码 | Git 提交、全路由清单、方法、完整路径、操作 ID、参数、请求响应模型、状态码、鉴权依赖、权限目录全部字段、动作映射、数据库元数据 | 每批都与同一份冻结快照比对，不用上一批结果滚动替换 |
| 重构前数据 | 目标库的资源目录、角色菜单、Casbin p/g 规则、策略版本、迁移版本 | 无额外资源修改、授权丢失和版本漂移；原始数据仅保存在受控位置 |

当前[逐接口对照表](backend_route_inventory.md)供人工审阅。实际实施前从目标提交重新生成机器可比对的快照，规范化无关排序，另查路由匹配顺序及重复注册。禁止忽略参数名、路径大小写、响应字段及权限描述。若源库本身已有差异，先登记并单独处理，不通过自动同步刷新基线。冻结基线的环境与执行增删授权、并发测试的可写测试库分开。

### 4.4 后续调整的实际命令

在 backend 目录选定同一 APP_ENV_FILE 与稳定的数据库，停止会改变授权的并发操作。只读命令不会运行应用生命周期。启动模式只控制服务启动，显式同步命令和管理员手动同步仍会写库。

```bash
export PERMISSION_RESOURCE_SYNC_MODE=check
./run.sh check-resources
snapshot_dir=$(mktemp -d)
uv run --no-sync python -m scripts.check_contract --freeze "$snapshot_dir/baseline.json"
# 每次移动模块后使用同一快照
./run.sh check-resources
uv run --no-sync python -m scripts.check_contract --compare "$snapshot_dir/baseline.json"
uv run --no-sync python -m unittest discover -s tests
```

快照保存完整路径、直接依赖、权限目录和菜单动作，以及 OpenAPI、模型和授权相关表的摘要。工具拒绝覆盖基线。摘要不能用来恢复数据，请另行备份。首次从旧版切换时，旧版没有此工具，需先在原版独立冻结基线。四个名称依赖 Python 包路径的同名模型由 `app/api/openapi.py` 保留历史组件标识。

## 5. 实施批次和每次迁移的检查

批次说明依赖关系。同一批次中的多个模块仍逐个迁移、逐个验证，不能等整批完成才运行权限检查。配置、文件、用户和会话的公共接口要先一起设计，允许通过短期兼容导入分次切换。

| 工作包 | 变更范围 | 先决条件与重点验证 |
| --- | --- | --- |
| A 保护机制 | 只读检查、启动模式、双基线、隔离数据库 | 先用删除路径、改方法、改参数名、权限依赖丢失等样本验证能发现风险，检查过程零写入 |
| B 路由装配 | 新增三个按端汇总入口，分步转移前缀 | A 通过。先保持原有最终路径，公开配置切换与 C 配合 |
| C 基础服务 | 日志写入、配置与邮件、限流、文件、字典 | 先提取共享接口，再逐个换调用方；校验公开字段、热更新、上传归属、邮件凭据及审计 |
| D 用户和认证 | 两端认证、用户模型、会话、头像、后台用户管理 | 依赖 C 的运行时配置、文件和日志。先共用类型和数据模型，再迁移两端策略和公共算法，最后移除旧导入 |
| E 管理端领域 | system/account、department、menu、role、policy，以及 assets | 从 B 起即可规划。先稳定 policy 的依赖入口，再逐个拆分路由、模型及动作。与 D 联合检查管理员会话和角色有效性 |
| F 收尾 | 移除兼容层、更新脚本、文档和项目 Skills，加入持续集成检查 | 所有业务入口已切换。验证新装、存量升级及回退演练 |

**每迁移一个模块立即执行以下步骤，包括只调整导入路径的迁移。**

1. 在独立进程重新加载应用，检查旧导入残留、重复模型、重复路由、包循环和处理函数所属目录。
2. 比对冻结的代码基线。按完整方法和路径比对全部操作，再按权限码核对全部资源、基础权限及菜单动作。
3. 运行只读检查命令。新增、更新、失效、冲突、预计撤销和非预期再激活均为零，并与冻结的数据基线独立比对。
4. 在隔离库执行本模块的允许、拒绝和关联业务测试。比对零业务写入场景下的策略版本、菜单和授权，验证检查本身无副作用。
5. 记录模块、提交号、检查结果与回退点。任一项异常即暂停后续迁移，回到上一个通过点或修复后重验。不得运行写入同步来消除差异。

### 5.1 自动化检查与维护

- 路由归属测试从 FastAPI 完整路由上下文读取处理函数模块名，按规划的前缀表校验包路径。处理动态配置注册和有装饰器的函数，单独列出无权限编码的入口。检查只报警或阻止合并，不参与生产授权。
- 解析 Python 导入，覆盖绝对导入、相对导入和包重导出，禁止管理端与客户端互相依赖、共享层依赖端模块，以及 core 导入业务层。对集中装配文件单独规定允许的依赖。
- 检查 ACTIONS 使用的权限码全部存在，基础权限仍可用，受保护目录和动作键保持一致。对同一路径不同方法分别验证允许和拒绝，检查不能越权委派角色和权限。
- 更新 `AGENTS.md`、项目后端开发、Casbin、验证及升级相关 Skills，补充新模块生成规则、路由注册位置、编码示例和只读检查操作。后续业务新增资源应单独评审其预期差异。

## 6. 验收、部署和回退

### 6.1 验收清单

| 范围 | 通过条件 |
| --- | --- |
| API | 基线 84 个路径、112 个操作逐条一致，包含未进入权限目录的 23 个操作。无重复前缀、重定向或鉴权条件变化 |
| 权限 | 89 个权限码及各项元数据逐条一致，目录检查零差异，普通角色授权和菜单不变，超级管理员保护有效 |
| 角色和账号 | 角色分页与无分页兼容响应、授权树依赖、账号分配角色、部门筛选、停用和会话撤销保持原行为 |
| 认证 | 两端令牌隔离、登录、刷新、重放、强制改密、旧会话失效、并发刷新与停用均通过 |
| 配置 | 匿名公开字段无增减、修改与恢复默认立即反映到后续请求，多实例一致，限流窗口语义不变 |
| 文件与日志 | 相同数字 ID 的两端账号不能互读私有文件；头像、回收站、字典、邮件和审计回归通过 |
| 数据库 | 映射模型完整，Alembic 无结构差异，不生成迁移、不改历史版本、不重建数据 |
| 升级 | 新安装及带普通角色授权的存量库副本都验证通过，回退旧代码可正常工作 |

现有检查命令在 backend 目录执行。

```bash
uv run --no-sync --with ruff ruff check app migrations scripts tests
uv run --no-sync --with mypy mypy app
uv run --no-sync alembic check
```

另在仓库根目录运行 `bash scripts/check_install.sh`，显式指定测试 APP_ENV_FILE、空的 `tpl_check_*` 数据库和隔离 Redis。存量库副本另做只读比对，不运行初始化或 reset。管理端联调角色授权、动态菜单、登录页配置和文件访问。前端验证在 frontend-admin 执行 `pnpm run tsc`、`pnpm run biome:lint`、`pnpm run test`、`pnpm run build`。

### 6.2 部署与回退

1. 部署前保留旧构建和受控备份，确认目标库、运行模式与冻结基线。先在预发布环境执行只读比对，再启动新实例。纯目录重构没有预期的权限变更，不用写入式同步修正差异。
2. 检查就绪探针、公开配置、两端认证和普通管理员受限操作。确认无需迁移、权限变更或用户重新登录。出现异常立即停止扩大发布。
3. 若未发生数据写入，切回旧构建并复核基线。若发生意外同步，先停止同步和相关授权写入，保留现场差异及审计记录，再从备份中逐项核对恢复受影响的资源和授权。保留期间合法授权变化，禁止直接覆盖整库。恢复后按项目机制递增策略版本、重载并通知各实例，再复核允许和拒绝结果。

本方案仅调整后端组织方式及迁移保护能力。现阶段不发布新版本，不修改业务数据，不增加会员、微信或云厂商功能。
