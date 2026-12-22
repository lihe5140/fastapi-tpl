# 部署、升级与恢复

单机部署可以使用 [Docker Compose](compose.md)。下文保留手动部署和历史开发库升级流程。

初始迁移 `0001_initial` 直接建立 24 张业务表。当前模板头为 `0004_operation_audit`，已在初始基线的库可直接执行[资产示例升级](#资产示例升级)。迁移冻结表结构，初始菜单、角色及授权由初始化流程写入。开发空库在 `backend/` 执行 `./run.sh init`。已有数据请先阅读[已有开发库](#已有开发库)。

部署前核对[系统配置](system_config.md)、[字典](data_dictionary.md)、[邮件密钥](mail.md#部署)、[文件存储](file_management.md)、[部门归属](department_management.md)和[客户端会话](client_users.md)。自定义脚本的导入路径见[模块映射与检查命令](backend_module_refactor.md#44-后续调整的实际命令)。

## 数据库表前缀

`DATABASE_TABLE_PREFIX` 是进程启动配置。在开发环境设置于 `backend/env/.env.dev`，单机 Compose 设置于 `deploy/.env`。默认空字符串。非空时限 24 个字符，以小写字母开头、下划线结尾，中间只允许小写字母、数字和下划线。所有进程须使用相同配置并重启，后台系统参数不提供在线修改。

| 配置 | 管理员表 | 授权表 | 配置表 |
| --- | --- | --- | --- |
| 空 | admin_account | casbin_rule | sys_config |
| `tpl_` | tpl_admin_account | tpl_casbin_rule | tpl_sys_config |

前缀覆盖全部 24 张模板业务表。索引和约束保持原逻辑名称，`alembic_version` 保持独立。每个应用仍应使用独立 MySQL 数据库，不能依靠此配置实现同库多套部署或多租户隔离。表级授权、视图、触发器、存储过程、外部报表及自定义原生 SQL 须另行检查。

**新装**　初始化前确定前缀。初始迁移直接使用目标表名、外键与索引，不经过中间改名步骤。已有开发库须先按下文使用原前缀完成基线切换。

**已使用新基线的数据库**　修改配置文件本身不会迁移数据。先在当前配置下备份并验证可恢复性，暂停 API、定时任务和其他写入者。在 `backend/` 中执行以下命令，生产环境须指定正确的 `APP_ENV_FILE` 和数据库连接。

```bash
./run.sh check-resources
./run.sh rename-tables --to tpl_
# 核对目标数据库、全部表名和备份后执行
./run.sh rename-tables --to tpl_ --apply
# 现在把所有部署配置改为 DATABASE_TABLE_PREFIX=tpl_，同步更新 shell 中的覆盖值
uv run --no-sync alembic check
./run.sh check-resources
```

确认检查通过后重启，验证登录、菜单和主要数据。命令只接受当前代码对应的单头数据库，遇到源表缺失、目标已存在或模型差异会停止。若执行中断，先核查实际表名和修订号。MySQL DDL 可能已经提交，不要重复初始化或手动 stamp。预览可重复运行，无需同步授权。

**回退**　保持当前前缀配置，用 `./run.sh rename-tables --to ''` 预览，确认后追加 `--apply` 去掉前缀，再清空配置并检查。恢复备份时使用制作备份当时的前缀和版本。切勿通过降级到 base 去除前缀。

## 首次生产部署

以下示例使用 Linux、Nginx、systemd、MySQL 8 和 Redis。假设发布目录为 `/srv/admin/current`，服务账号为 `adminapp`。给该账号读取代码和配置的权限，在 MySQL 中预建专用数据库。配置文件放在发布目录之外，例如 `/etc/admin/app.env`，以数据库迁移账号执行一次迁移，服务运行时使用业务账号。

1. 按[生产启动检查](api_and_business.md#生产启动检查)配置独立可写目录、可信代理及认证。以 `backend/env/.env.dev.example` 为字段清单创建生产配置，设 `ENVIRONMENT=prod`、`DEBUG=false`、`USER_REGISTRATION_ENABLED=false`、`CORS_ORIGINS=["https://admin.example.com"]`，填写数据库与 Redis 的地址及凭据。分别运行两次 `openssl rand -hex 32` 生成独立的管理员和用户签名密钥。将文件权限设为仅服务账号可读写。
2. 以下命令在发布目录的 `backend/` 执行。新装用专用空库，已有安装走下节的增量升级。

   ```bash
   export APP_ENV_FILE=/etc/admin/app.env
   uv venv --managed-python
   ./run.sh sync
   .venv/bin/alembic upgrade head
   .venv/bin/python -m scripts.seed_data --fresh-install
   ./run.sh sync-resources
   .venv/bin/python -m scripts.create_admin --username admin
   ```

3. 在 `frontend-admin/` 执行 `pnpm install --frozen-lockfile` 和 `pnpm run build`。企业可将 `UMI_APP_BRAND_NAME`、`UMI_APP_BRAND_LOGO`、`UMI_APP_LOGIN_TITLE` 写入构建环境；标识可指向企业静态资源地址。更新这些值后重新构建。同域部署保持 `UMI_APP_BACKEND_API_BASE_URL` 为空。
4. 将以下服务配置保存为 `/etc/systemd/system/enterprise-admin.service`，执行 `systemctl daemon-reload` 和 `systemctl enable --now enterprise-admin`。

   ```ini
   [Unit]
   Description=Enterprise Admin API
   After=network-online.target

   [Service]
   User=adminapp
   WorkingDirectory=/srv/admin/current/backend
   Environment=APP_ENV_FILE=/etc/admin/app.env
   ExecStart=/srv/admin/current/backend/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
   Restart=on-failure

   [Install]
   WantedBy=multi-user.target
   ```

5. 在企业已有的 HTTPS Nginx server 块中加入下面的配置，替换为企业域名及证书，执行 `nginx -t` 后重载。探针可由本机监控直接访问 API。

   ```nginx
   root /srv/admin/current/frontend-admin/dist;
   location /api/ {
       proxy_pass http://127.0.0.1:8000;
       proxy_set_header Host $host;
       proxy_set_header X-Forwarded-Proto $scheme;
       proxy_set_header X-Forwarded-For $remote_addr;
   }
   location / { try_files $uri /index.html; }
   ```

6. 检查 `curl -fsS http://127.0.0.1:8000/health/ready`、浏览器登录、只读账号的菜单和资产查询。将 `/etc/admin/app.env`、企业品牌构建变量、上一版代码与静态产物纳入企业备份。

## 已有开发库

仅适用于首版发布前从旧迁移链切换的标准开发库。停止写入，备份数据库、配置和上传目录，在恢复出的副本上先演练。确认 `APP_ENV_FILE` 与实际连接目标，以下命令均在 `backend/` 执行。

先用原代码确认旧修订、数据库和前缀。旧链从未发布，只有开发环境可使用以下切换脚本。即使旧记录已经是 `0001_initial`，也要根据实际表结构判断。不要在旧库上直接执行 init、reset 或 stamp。

| 旧单头 | 操作 |
| --- | --- |
| 原始 14 条链 | 若早于 `0014_developer`，先在旧提交 `db3d034` 升级至该末版，再切换新代码 |
| `0014_developer` 或上一轮 23 表的 `0001_initial` | 校验原有结构后补建空的 `user_management` 表，保留业务数据 |
| `0002_user_management` | 核对并更新旧版表注释和字段注释 |
| `0003_user_labels`、`0004_table_prefix` | 原样保留表名和数据，结构一致时仅更新迁移记录 |
| 当前 24 表的 `0001_initial` | 复核结构，重复执行无写入 |

对需要补表或从 0002 切换的库，仅更新原父目录、路径、类型和名称均匹配的“客户端用户”内置菜单。企业自有迁移、未知修订和多头数据库需单独评审。

```bash
export PERMISSION_RESOURCE_SYNC_MODE=check
uv run --no-sync python -m scripts.rebase_dev
# 核对预览和备份后执行
uv run --no-sync python -m scripts.rebase_dev --apply
# 基线对齐后，继续以下增量升级
./run.sh upgrade
uv run --no-sync python -m scripts.seed_asset_categories
uv run --no-sync alembic current
uv run --no-sync alembic check
./run.sh check-resources
```

预期唯一版本为 `0004_operation_audit`。核对下节列出的新增权限。结构不符时先排查实际差异。MySQL DDL 可能已提交，回退应恢复匹配的备份、配置及旧代码。`alembic downgrade base` 会删除全部业务表，仅可在一次性测试库使用。

## 操作审计升级

从上一开发提交升级时，先备份数据库并暂停写入。在 backend 运行 `./run.sh upgrade`，确认迁移至 [0004_operation_audit](../backend/migrations/versions/0004_operation_audit.py)。该修订给操作日志表添加 4 个可空字段和 2 个索引，沿用现有表前缀。大表请提前评估建索引时间。旧日志不回填，已有摘要仅在读取时过滤，旧库与备份仍需严格控制访问。

运行 `./run.sh check-resources`。从上一提交的完整基线应新增 2 条权限、更新 3 条日志配置说明，无退役或撤权。确认后执行 `./run.sh sync-resources`，再次检查应为 95 项且零差异。默认自动同步的开发库可能已完成同步。按需授权[日志详情与载荷](system_config.md#操作日志采集)。已有调用方应改用详情接口读取 user_agent 和 error_message，避免依赖旧摘要中展开的表单值。

回退前导出需要保留的审计证据。降级到 `0003_menu_codes` 会删除新增列、索引及其中的载荷。数据库降级不会清理新增的权限和配置，完整回退请恢复匹配的数据库备份与旧代码，再核对权限资源。

## 菜单编码升级

从 `0002_asset_example` 升级时备份数据库、停止所有旧 API 实例和写入任务。先在副本中验证。保持原有环境文件和表前缀，在 backend 下执行以下命令。更早的开发库先按对应基线流程处理，升级到 head 会一并应用此迁移。

```bash
export PERMISSION_RESOURCE_SYNC_MODE=check
./run.sh check-resources
./run.sh upgrade
uv run --no-sync alembic current
uv run --no-sync alembic check
./run.sh check-resources
```

[0003_menu_codes](../backend/migrations/versions/0003_menu_codes.py) 按固定旧编码和菜单类型匹配。保留菜单 ID、父子关系、企业自定义路径和名称，跳过缺失或类型不同的项。仅变更匹配的菜单编码和 Casbin 精确菜单资源 `/__menu__/{code}`，有变化时递增一次策略版本。已有 API 路径、权限编码、角色关系、通配菜单授权不变。单独升级菜单编码时权限资源无变化，升级至当前头还需执行[操作审计升级](#操作审计升级)。已有第三方角色授权客户端须同步更新 menu_code。

| 原编码 | 新编码 |
| --- | --- |
| `admin` | `system` |
| `admin.accounts` | `system.accounts` |
| `admin.departments` | `system.departments` |
| `admin.permissions` | `developer` |
| `admin.roles` | `system.roles` |
| `admin.menus` | `system.menus` |
| `admin.api_resources` | `developer.resources` |
| `admin.policies` | `developer.policies` |
| `admin.logs` | `logs` |
| `admin.logs.login` | `logs.login` |
| `admin.logs.operation` | `logs.operation` |

目标编码或对应菜单授权冲突时，迁移在写入前中止。先核对企业菜单归属与角色授权，不能直接删除冲突行或强制 stamp。该数据迁移依赖在线检查，不使用离线 SQL。验证完成后部署配套前端并重启 API，检查普通角色菜单、授权回显和访问权限。需要回退时先停止服务，在已备份的副本验证 `uv run --no-sync alembic downgrade 0002_asset_example` 后再切回旧版程序。若升级后重新分配了相关编码，先人工核对或恢复配套备份。

## 资产示例升级

已确认使用 24 表初始基线的库先停止写入并备份数据库、文件、配置，在 backend 下执行以下操作。已按上一节完成增量升级的库只需复核。

```bash
export PERMISSION_RESOURCE_SYNC_MODE=check
./run.sh upgrade
uv run --no-sync alembic check
uv run --no-sync python -m scripts.seed_asset_categories
./run.sh check-resources
# 确认差异后执行
./run.sh sync-resources
./run.sh check-resources
```

从原 89 项资源升级只应新增 assets.detail、assets.update、assets.delete 和 assets.status，旧授权无退役、无撤销。首次只读检查有差异时会返回非零。普通角色按需补授权。新增分类仅在启用且字典不存在时写入。历史资产保留主键和名称，状态为 active，未知归属、时间和创建人留空。切换 self 前先处理历史归属。

回退将丢失新增字段。检测到软删除或附件引用时在线 downgrade 会停止。优先恢复配套数据库、文件和旧程序备份，避免直接降级或离线执行破坏性 SQL。

## 客户端用户管理升级

已有库先完成上述基线检查。核对菜单、用户备注、账号状态和权限。对早于用户管理调整的库，第一次检查发现差异会返回非零。预期退役 `user.account.update`、`user.account.delete`，新增 `user.account.management`、`user.account.remark`，逐条核对预计撤销的普通角色授权。确认后执行 `./run.sh sync-resources` 和 `./run.sh check-resources`，检查无差异再启动配套前后端。已有新增权限保留，后台新增开关默认关闭。重新审核管理信息和备注权限，测试[注册和状态管理](client_users.md)。

旧版本不受后台新增开关约束。回退前应限制后台访问、停写并导出新增记录，恢复匹配的备份和旧代码。已撤销的授权不会通过资源同步自动恢复。

## 模板发布后的升级约定

- 在企业仓库的升级分支合入已审核的模板版本。检查企业自有迁移和共享注册入口，先在数据库副本上验证迁移。
- 停止应用写入后备份数据库及配置，验证备份可在独立环境恢复。安装新版本依赖，执行 `.venv/bin/alembic upgrade head` 和 `./run.sh sync-resources`，再切换 API 和前端产物。避免不同版本的实例同时同步目录。
- 迁移失败时检查 MySQL 实际表结构和 Alembic 修订记录。恢复前保留升级后新增的业务数据，并用同版配置、代码和静态产物恢复。执行 `alembic downgrade base` 会删除模板表和数据，仅用于明确要清空的开发库或一次性测试库。

## 排障、审计与发布

- `/health/live` 表示进程存活，`/health/ready` 同时查询 MySQL、Redis。就绪返回 503 时从服务主机分别检查数据库连接与 Redis PING；连接被拒绝时检查 systemd 日志，应用也会在启动时校验依赖。
- 在浏览器网络面板获取响应头 `X-Request-ID`，执行 `journalctl -u enterprise-admin --since today | grep -F -- '请求ID'` 查找 API 请求记录。登录事件和管理操作可在后台“审计日志”查询。
- 在 `backend/` 指定生产 `APP_ENV_FILE` 后执行 `.venv/bin/python -m scripts.prune_logs` 预览过期条数，确认企业保留周期并备份后加 `--apply` 执行。定时任务可保存标准输出的 JSON（截止时间、各表行数和执行模式），作为清理记录。
- 发布前核对三处版本和变更记录。GitHub Actions 的根工作流覆盖全新安装和前端四项检查。后续发布带增量迁移的版本时，补充从上一发布版本升级的验证。若托管在其他平台，复用相同命令。发布负责人在检查通过的提交上创建 `vX.Y.Z` 标签，并将升级说明随标签发布。

## 权限资源和策略列表分页

本次接口调整无需数据库结构迁移。请同时更新前后端，在 `backend/` 执行 `./run.sh sync-resources` 后启动新版服务。

- `GET /api/v1/admin/policy-resources` 与 `GET /api/v1/admin/policies` 接受 `page`（从 1 开始）和 `page_size`（默认 20，最大 100），返回值由数组改为含 `items`、`total`、`page`、`page_size` 的对象。自定义客户端需按页读取，导出全部数据时请遍历所有页。策略接口可按 `ptype=p` 或 `ptype=g` 筛选。
- 资源列表新增 `id`。使用 `GET /api/v1/admin/policy-resources/{resource_id}/roles` 查询关联角色编码。普通角色需在“角色管理 → API 权限资源”下勾选“查看关联角色”（`system.policy.resource_roles`），原有的 Casbin 策略查看权限不会自动授予此操作。
- 回退时一并切回旧版前后端并重新同步资源。同步将撤销新接口的普通角色授权，重新升级后需按需授权。

## 前端路由兼容

新安装使用 [menus.json](../backend/scripts/data/menus.json)。开发工具为顶级菜单，旧的 `/system/developer` 系列地址仍支持跳转。基线切换保留菜单信息，后续 0003 按上表调整菜单编码及精确授权。

| 旧页面地址 | 新地址 |
| --- | --- |
| `/user/login` | `/auth/login` |
| `/account/profile`、`/account/password` | `/auth/profile`、`/auth/password` |
| `/admin` 及其 accounts、departments、roles、menus 子页面 | `/system` 及同名子页面 |
| `/admin/permissions` | `/developer`，默认进入 resources |
| `/admin/policy-resources`、`/admin/policies` | `/developer/resources`、`/developer/policies` |
| `/admin/logs` 及其 login、operation 子页面 | `/logs` 及同名子页面 |
