# 部署、升级与恢复

单机部署可以使用 [Docker Compose](compose.md)。下文保留手动部署和历史开发库升级流程。

首版以 `0001_initial` 建立 23 张业务表，`0002_user_management` 再增加一张内部管理表。当前头为 `0003_user_labels`。迁移冻结表结构，初始菜单、角色及授权由初始化流程写入。开发空库在 `backend/` 执行 `./run.sh init`。已有数据请先阅读[已有开发库](#已有开发库)。

部署前核对[系统配置](system_config.md)、[字典](data_dictionary.md)、[邮件密钥](mail.md#部署)、[文件存储](file_management.md)、[部门归属](department_management.md)和[客户端会话](client_users.md)。自定义脚本的导入路径见[模块映射与检查命令](backend_module_refactor.md#44-后续调整的实际命令)。

## 首次生产部署

以下示例使用 Linux、Nginx、systemd、MySQL 8 和 Redis。假设发布目录为 `/srv/admin/current`，服务账号为 `adminapp`。给该账号读取代码和配置的权限，在 MySQL 中预建专用数据库。配置文件放在发布目录之外，例如 `/etc/admin/app.env`，以数据库迁移账号执行一次迁移，服务运行时使用业务账号。

1. 以 `backend/env/.env.dev.example` 为字段清单创建生产配置，设 `ENVIRONMENT=prod`、`DEBUG=false`、`USER_REGISTRATION_ENABLED=false`、`CORS_ORIGINS=["https://admin.example.com"]`，填写数据库与 Redis 的地址及凭据。分别运行两次 `openssl rand -hex 32` 生成独立的管理员和用户签名密钥。将文件权限设为仅服务账号可读写。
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

1. 使用旧提交 `db3d034` 运行 `uv run --no-sync alembic current`。若早于 `0014_developer`，按该提交的升级说明执行 `./run.sh upgrade`，核对菜单、会话和授权，确认唯一版本为 `0014_developer`。旧链也有名为 `0001_initial` 的修订，直接切换新代码执行 `upgrade head` 会漏建后续表。
2. 在旧代码运行 `uv run --no-sync alembic check` 和 `./run.sh check-resources`，保存结果。切换新代码后先预检，确认通过后再执行写入。

```bash
uv run --no-sync python -m scripts.rebase_dev
uv run --no-sync python -m scripts.rebase_dev --apply
uv run --no-sync alembic current
```

脚本仅在 dev 环境运行，核对 0001 的表结构。只有旧单头 `0014_developer` 可更新版本记录，已匹配新基线时重复执行无变化。检查失败时先核对实际结构和旧迁移历史。企业自有表或分支需要单独评审。禁止强制 stamp、重新初始化或重放历史时间转换及种子数据。

确认版本为 `0001_initial`，业务行、菜单和权限与备份一致，再继续下一节。如需撤回，停止服务，保留新增数据，恢复切换前备份及匹配的旧代码。`downgrade base` 会删除全部业务表。

## 客户端用户管理升级

已使用合并后 `0001_initial` 的库直接从这里开始。停止旧实例写入和自动同步，备份数据库、配置和上传目录。先在副本演练。确认目标配置，在 `backend/` 执行以下命令。

```bash
export PERMISSION_RESOURCE_SYNC_MODE=check
uv run --no-sync alembic current
./run.sh upgrade
uv run --no-sync alembic check
./run.sh check-resources
```

从 0002 升级到 0003 时，先备份并确认 `user_management.user_id` 仍为模板的 BIGINT 非空列。0003 重新声明该列和表注释。企业若自定义过该列或注释，请先审查 DDL。只有原父目录编码 users 下的内置 users.accounts 菜单仍为原路径、类型和“客户端用户”名称时才更新为“用户管理”。检查权限资源中 user.account 组的名称差异，按需同步。单独从 0003 回退到 0002 保留显示名称和注释，以免覆盖管理员定制。完整恢复使用升级前备份。

从 0001 迁移至 `0002_user_management` 只创建 `user_management` 表，无需回填。第一次检查发现差异会返回非零。预期退役 `user.account.update`、`user.account.delete`，新增 `user.account.management`、`user.account.remark`，逐条核对预计撤销的普通角色授权。确认后执行 `./run.sh sync-resources` 和 `./run.sh check-resources`，检查无差异再启动配套前后端。已有新增权限保留，后台新增开关默认关闭。重新审核管理信息和备注权限，测试[注册和状态管理](client_users.md)。

回退前停写并导出内部管理记录、系统设置和角色授权。仅在标准模板 0002 或 0003 单头上可用当前迁移文件执行 `uv run --no-sync alembic downgrade 0001_initial`，会删除管理表及全部备注、停用信息，账号状态不变。旧版不受后台新增开关约束，切回前需限制后台访问。恢复匹配的旧代码并按旧版本检查、同步权限，已撤销的授权不会自动恢复。需要完整恢复时使用升级前备份并核对新增业务数据。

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

新安装使用 [menus.json](../backend/scripts/data/menus.json)。开发工具为顶级菜单，旧的 `/system/developer` 系列地址仍支持跳转。切换基线不改菜单编码、路径或授权。

| 旧页面地址 | 新地址 |
| --- | --- |
| `/user/login` | `/auth/login` |
| `/account/profile`、`/account/password` | `/auth/profile`、`/auth/password` |
| `/admin` 及其 accounts、departments、roles、menus 子页面 | `/system` 及同名子页面 |
| `/admin/permissions` | `/developer`，默认进入 resources |
| `/admin/policy-resources`、`/admin/policies` | `/developer/resources`、`/developer/policies` |
| `/admin/logs` 及其 login、operation 子页面 | `/logs` 及同名子页面 |
