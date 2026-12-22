# 部署、升级与恢复

单机部署可以使用 [Docker Compose](compose.md)。下文保留手动部署和历史开发库升级流程。

初始迁移 `0001_initial` 直接建立 24 张业务表。基线包含资产完整结构和操作审计字段。当前模板迁移头为 [0002_user_username](#客户端用户名升级)。迁移冻结表结构，初始菜单、角色及授权由初始化流程写入。开发空库在 `backend/` 执行 `./run.sh init`。已有数据请先阅读[已有开发库](#已有开发库)。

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

## 客户端用户名升级

已使用完整基线（如提交 `95bbbc4`）的数据库，先备份并暂停写入，在 `backend/` 下执行 `./run.sh upgrade`，随后运行 `uv run --no-sync alembic check`。更早的开发库先按[已有开发库](#已有开发库)核对迁移链。已升级至 `0002_user_username` 的数据库无需运行基线切换脚本。

[0002_user_username](../backend/migrations/versions/0002_user_username.py) 为已有用户回填唯一用户名 `user_<id>`，保留原账号 ID 和状态。`username_changed_at` 初始为空，每位用户仍可自主修改一次。回退到 `0001_initial` 会丢失用户名和改名记录，重新升级会重置修改机会。回退前请单独保存这两列及账号 ID，恢复服务前核对数据和修改次数。

## 已有开发库

仅适用于首版发布前从旧迁移链切换的标准开发库。停止写入，备份数据库、配置和上传目录，在恢复出的副本上先演练。确认 `APP_ENV_FILE` 与实际连接目标，以下命令均在 `backend/` 执行。

首版基线已重新冻结。**旧链中的 `0001_initial` 与当前迁移同名，表结构可能不同。** 不要直接执行 init、reset、stamp 或 downgrade。先用原代码确认数据库、前缀及所属迁移链。

| 现有开发库 | 切换前准备 |
| --- | --- |
| 合并前的 `0004_operation_audit` | 直接使用下方当前脚本，完整结构一致时只改版本记录 |
| 上一轮 24 表的 `0001_initial`、`0002_asset_example`、`0003_menu_codes` | 在合并前提交 `9fcff4a` 执行 `./run.sh upgrade` 到 `0004_operation_audit` |
| 23 表的 `0001_initial`、`0014_developer`、`0002_user_management`、`0003_user_labels`、`0004_table_prefix` | 在 `9fcff4a` 先运行该提交的 `scripts.rebase_dev` 预览并加 `--apply` 补齐历史结构，再运行 `./run.sh upgrade` |
| 最早 14 条链且早于 `0014_developer` | 先用 `db3d034` 升级到 `0014_developer`，再按上一行处理 |
| 当前完整基线 `0001_initial` | 重复核对不写入 |

历史代码可用 `git worktree add --detach ../tpl-before-initial 9fcff4a` 单独检出。在对应的 backend 目录准备依赖，显式指定同一份绝对路径 APP_ENV_FILE 和相同表前缀。旧代码完成升级后先运行 `uv run --no-sync alembic check`，再回到当前代码执行以下命令。企业自有迁移、未知修订和多头数据库需要单独评审，不能套用模板版本号。

```bash
export PERMISSION_RESOURCE_SYNC_MODE=check
uv run --no-sync python -m scripts.rebase_dev
# 核对预览和备份后执行
uv run --no-sync python -m scripts.rebase_dev --apply
./run.sh upgrade
uv run --no-sync alembic current
uv run --no-sync alembic check
./run.sh check-resources
```

执行升级后预期唯一版本为 `0002_user_username`。从完整的上一提交切换，95 个权限资源应零差异。切换脚本不修改业务表、种子或授权。从更早的提交升级时，按下文核对累计差异，确认后执行 `./run.sh sync-resources` 并复查。回退需恢复匹配的备份、配置及旧代码。当前 `alembic downgrade base` 会删除全部业务表，仅可在一次性测试库使用。

## 操作审计升级

新基线已包含请求 ID、业务标识、脱敏载荷、变更字段和两个索引。旧日志不回填，已有摘要仅在读取时过滤。旧库与备份仍需严格控制访问。从操作审计功能上线前的提交升级时，核对新增的两项授权及三条日志配置说明。按需授权[日志详情与载荷](system_config.md#操作日志采集)。已有调用方应改用详情接口读取 user_agent 和 error_message。

## 菜单编码升级

新库通过 [menus.json](../backend/scripts/data/menus.json) 直接写入当前菜单编码。旧库在合并前的迁移链中完成以下映射和相应 Casbin 精确菜单授权转换，保留主键、父子关系、企业自定义路径与名称。若目标编码或对应授权冲突，应先核对归属，禁止强制跳过。新基线不重复执行数据转换。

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

## 资产示例升级

新基线包含资产分类、状态、部门外键、创建和更新信息、软删除与索引。旧版资产增量升级在合并前的代码上执行。历史资产保留主键和名称，状态为 active，未知归属、时间和创建人留空。切换 self 前先处理历史归属。

缺少资产分类时，在当前 backend 执行 `uv run --no-sync python -m scripts.seed_asset_categories`。核对新增的 assets.detail、assets.update、assets.delete 和 assets.status 权限，按需授权。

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
