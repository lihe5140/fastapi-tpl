# 部署、升级与恢复

升级到 0012_users 会让客户端用户重新登录，请先阅读[客户端接入及回退说明](client_users.md#升级与回退)。

升级到 0011_department 前，请先检查[预留字段、部门映射与回退影响](department_management.md#升级与回退)。

部署邮件服务前请核对[独立密钥、允许列表及资源同步步骤](mail.md#部署)。

升级到 0010_files 前，请核对[持久化目录、头像迁移和回退步骤](file_management.md)。

升级到 0008_system_config 前，请核对[配置范围、权限同步与回退步骤](system_config.md)。
升级到 0009_dictionary 时，请核对[字典菜单、权限及回退影响](data_dictionary.md#升级与回退)。

## 后端模块重组

本次仅重组 Python 包，现有 0012_users 库无须新增迁移、重新初始化或清理授权。先更新自定义脚本中的导入，参考[模块映射与检查命令](backend_module_refactor.md#44-后续调整的实际命令)。在同一环境下运行 `./run.sh check-resources` 及 `uv run --no-sync alembic check`。出现非预期差异时先核对路径、参数名和权限依赖。仅包结构变动且没有数据写入时可以直接回退构建。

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

当前开发阶段以 `0001_initial` 作为首条迁移。空数据库直接执行 `./run.sh init`，由 Alembic 建表，再导入角色、菜单和权限初始数据。

如果旧开发库使用 `0005_accounts_assets` 且需要保留数据，先备份。用切换前的代码执行 `.venv/bin/alembic current` 和 `.venv/bin/alembic check`，确认只有这一条旧修订记录，并且数据库结构与模型一致。然后在同一个开发库执行：

```sql
UPDATE alembic_version
SET version_num = '0001_initial'
WHERE version_num = '0005_accounts_assets';
```

确认只更新了一行，再用当前代码执行 `.venv/bin/alembic current` 和 `.venv/bin/alembic check`。更早的开发库须先通过原迁移链补齐结构，然后才能更新记录。

## 模板发布后的升级约定

- 在企业仓库的升级分支合入已审核的模板版本。检查企业自有迁移和共享注册入口，先在数据库副本上验证迁移。
- 停止应用写入后备份数据库及配置，验证备份可在独立环境恢复。安装新版本依赖，执行 `.venv/bin/alembic upgrade head` 和 `./run.sh sync-resources`，再切换 API 和前端产物。避免不同版本的实例同时同步目录。
- 迁移失败时检查 MySQL 实际表结构和 Alembic 修订记录。恢复前保留升级后新增的业务数据，并用同版配置、代码和静态产物恢复。执行 `alembic downgrade base` 会删除模板表和数据，仅用于明确要清空的开发库或一次性测试库。

## 排障、审计与发布

- `/health/live` 表示进程存活，`/health/ready` 同时查询 MySQL、Redis。就绪返回 503 时从服务主机分别检查数据库连接与 Redis PING；连接被拒绝时检查 systemd 日志，应用也会在启动时校验依赖。
- 在浏览器网络面板获取响应头 `X-Request-ID`，执行 `journalctl -u enterprise-admin --since today | grep -F -- '请求ID'` 查找 API 请求记录。登录事件和管理操作可在后台“审计日志”查询。
- 在 `backend/` 指定生产 `APP_ENV_FILE` 后执行 `.venv/bin/python -m scripts.prune_logs` 预览过期条数，确认企业保留周期并备份后加 `--apply` 执行。定时任务可保存标准输出的 JSON（截止时间、各表行数和执行模式），作为清理记录。
- 发布前核对三处版本和变更记录。GitHub Actions 的根工作流覆盖全新安装和前端四项检查。后续发布带增量迁移的版本时，补充从上一发布版本升级的验证。若托管在其他平台，复用相同命令。发布负责人在检查通过的提交上创建 `vX.Y.Z` 标签，并将升级说明随标签发布。

## 0002_api_resources 升级与回退

从 `0001_initial` 升级时新增资源表。使用同一个 `APP_ENV_FILE` 执行迁移和同步。非开发环境在启动时只校验目录，检测到差异会停止启动。首次同步保留现有策略。后续同步前核对变更清单，删除接口或修改方法、路径将撤销对应旧授权，升级后须重新审核授权。同步结果记录在操作日志中。

回退前停止服务，使用新版本的 `.venv/bin/alembic downgrade 0001_initial` 删除目录表，再切回旧版代码。降级不会恢复已撤销的授权，按升级前备份核对并恢复相关策略。

## 0003_menu_layout 与单角色升级

1. 备份菜单、账号和策略。先在旧版检查下列查询结果，整理多角色或无角色账号，确保至少有一个启用的管理员仅绑定 `super_admin`。新版只接受一个有效角色，遇到多角色不会自动选取或合并。确认既有业务角色具备当前管理员和退出登录权限。

   ```sql
   SELECT a.id, a.username, COUNT(g.id) AS role_count
   FROM admin_account a
   LEFT JOIN casbin_rule g ON g.ptype='g' AND g.v0=CAST(a.id AS CHAR)
   WHERE a.deleted_at IS NULL
   GROUP BY a.id, a.username HAVING COUNT(g.id) <> 1;
   ```

2. 旧实例停止写入后，在同一配置下执行 `./run.sh upgrade` 和 `./run.sh sync-resources`。迁移将默认角色、菜单管理移至系统管理，将原权限目录改为开发工具，保留菜单编码与页面地址。定制过目录名称、路径或父级的安装需核对层级。
3. 同步会让旧的批量成员绑定及独立菜单、API 授权接口失效，撤销这些接口的旧策略。前后端一起部署。用超级管理员检查普通管理角色是否需要新增的编辑账号、分配角色和配置权限能力。在保存统一授权前，核对旧版单独授予的菜单和 API 是否符合新的操作映射。
4. 回退时停止写入，执行 `.venv/bin/alembic downgrade 0002_api_resources` 恢复默认菜单布局，切回旧版前后端，按备份核对并恢复资源目录、菜单及授权。菜单降级不会恢复已撤销的授权或会话。

## 0004_role_remark 角色备注

在 `backend/` 执行 `./run.sh upgrade` 后再发布新版接口和前端。迁移只为 `admin_role` 添加可空的 `remark` 字段，最多 500 个字符，已有角色编码和授权保持不变。创建角色时可继续传入稳定编码，省略时由服务端生成。编辑角色不修改编码。

回退前导出需要保留的备注，切回旧版应用后使用含本迁移的版本执行 `.venv/bin/alembic downgrade 0003_menu_layout`。降级会删除备注列。

## 0005_permission_menu 权限管理

以下改名只适用于升级已有数据库。全新安装使用初始化数据，默认将“审计日志”和“开发工具”设为顶级目录。

升级前核对已有角色的 API 权限资源查看、同步资源和 Casbin 策略查看授权。新版在所有环境按角色授权，原 `ENABLE_DEVELOPER_TOOLS` 开关失效。曾经被开关屏蔽的授权会生效，请提前撤销不需要的权限。

在 `backend/` 执行 `./run.sh upgrade`，同时更新前后端并重启。迁移只将编码为 `admin.permissions`、路径为 `/admin/permissions`、名称为“开发工具”的顶级目录改名为“权限管理”，保留菜单 ID 和已有授权。定制过名称、路径或层级的实例请手动核对。

回退时执行 `.venv/bin/alembic downgrade 0004_role_remark`，切回旧版前后端和环境配置。降级会将匹配上述编码和路径且名为“权限管理”的顶级目录改回“开发工具”。若此前自行使用了同名目录，请按备份恢复名称。

## 0006_china_time 中国标准时间

项目 MySQL 连接的会话时区为 `+08:00`，不修改服务器全局配置。应用使用 `china_now()` 写入北京时间。独立数据库客户端如需让 `NOW()` 返回北京时间，可在当前连接执行 `SET SESSION time_zone = '+08:00';`。

升级前停止服务和定时任务，备份数据库并确认原有时间按 UTC 存储。在 `backend/` 执行 `./run.sh upgrade` 后启动新版服务。迁移会将模板 13 张表的 DATETIME 值统一加 8 小时，包括登录锁定、令牌过期和日志时间。空值保持不变。自定义业务表不在转换范围内。若曾手动调整过数据或混用时区，请先核对并还原为 UTC，避免重复偏移。

回退时停止写入，执行 `.venv/bin/alembic downgrade 0005_permission_menu` 将上述字段减 8 小时，再启动旧版服务。

## 权限资源和策略列表分页

本次接口调整无需数据库结构迁移。请同时更新前后端，在 `backend/` 执行 `./run.sh sync-resources` 后启动新版服务。

- `GET /api/v1/admin/policy-resources` 与 `GET /api/v1/admin/policies` 接受 `page`（从 1 开始）和 `page_size`（默认 20，最大 100），返回值由数组改为含 `items`、`total`、`page`、`page_size` 的对象。自定义客户端需按页读取，导出全部数据时请遍历所有页。策略接口可按 `ptype=p` 或 `ptype=g` 筛选。
- 资源列表新增 `id`。使用 `GET /api/v1/admin/policy-resources/{resource_id}/roles` 查询关联角色编码。普通角色需在“角色管理 → API 权限资源”下勾选“查看关联角色”（`system.policy.resource_roles`），原有的 Casbin 策略查看权限不会自动授予此操作。
- 回退时一并切回旧版前后端并重新同步资源。同步将撤销新接口的普通角色授权，重新升级后需按需授权。

## 0007_admin_bio 个人中心

在 `backend/` 执行 `./run.sh sync` 安装图片处理、表单上传和邮箱校验依赖，执行 `./run.sh upgrade` 为 `admin_profile` 增加可空的 `bio` 字段（最长 500 字），再启动新版服务并发布前端。已有账号首次保存资料或头像时自动创建资料记录。无需重建数据库、初始化菜单或重新分配角色。

在 0010_files 之前，头像默认保存在 `backend/var/avatars/`，可通过 `AVATAR_DIR` 指定持久化目录。服务进程需要读写权限，多实例应共享同一目录。反向代理需允许 2 MB 图片及 multipart 表单开销。图片由登录后的本人接口读取，勿将该目录映射为公开静态资源。备份和恢复时请一并处理数据库及头像文件。

回退前备份个人简介和头像目录，停止新版服务，在 `backend/` 执行 `.venv/bin/alembic downgrade 0006_china_time` 并切回旧代码和依赖。降级将删除个人简介列，保留原有资料字段和磁盘文件。

## 0013_menu_paths 前端路由调整

本次仅修改内置菜单的前端路径。菜单编码、菜单父级、API 地址、权限编码及 Casbin 规则保持原值。新安装直接使用新版 [menus.json](../backend/scripts/data/menus.json)，已有安装执行[增量迁移](../backend/migrations/versions/0013_menu_paths.py)。

| 旧页面地址 | 新地址 |
| --- | --- |
| `/user/login` | `/auth/login` |
| `/account/profile`、`/account/password` | `/auth/profile`、`/auth/password` |
| `/admin` 及其 accounts、departments、roles、menus 子页面 | `/system` 及同名子页面 |
| `/admin/permissions` | `/system/developer`，默认进入 resources |
| `/admin/policy-resources`、`/admin/policies` | `/system/developer/resources`、`/system/developer/policies` |
| `/admin/logs` 及其 login、operation 子页面 | `/logs` 及同名子页面 |

1. 升级前备份数据库、菜单路径和旧前端产物。比对企业路由及菜单，处理与新路径或兼容别名同名的定制页面。企业如已在 0012 上新增独立迁移，新增合并修订，参考[设备示例](../examples/enterprise/enterprise_merge_01.py)。
2. 先部署支持新旧地址的前端，配置 SPA 深链接回退。保留旧地址用于书签和登录回跳。确认反向代理放行新路径，尤其是 `/auth/*`、`/system/*` 和 `/logs/*`。API 仍由 `/api/v1/admin/*` 提供。
3. 停止菜单编辑。在 backend 执行 `./run.sh upgrade` 和 `./run.sh check-resources`。标准安装更新 11 条路径。迁移只修改编码、菜单类型和旧路径同时匹配且目标路径空闲的记录，保留自定义路径、外链及冲突项。对比迁移后的内置菜单与种子，逐项评审保留项，禁止用全量 seed 覆盖。验证登录、强制改密、菜单高亮、面包屑和普通角色访问权限。
4. 需回退时，先保留升级后新增或编辑的菜单。仅当模板处于 0013 单头且没有后续迁移时，在 backend 执行 `uv run --no-sync alembic downgrade 0012_users`，检查旧路径和授权后切回旧前端。逆向迁移按同样条件匹配，无法区分原本已使用新路径的自定义记录，需按备份复核。企业合并分支须按自身修订图回退。

## 0014_developer 独立开发工具

开发工具使用独立的 [developer 路由](../frontend-admin/config/routes/developer.ts) 和 `src/pages/developer/` 目录。开发工具、API 权限资源、Casbin 策略的内置菜单路径依次为 `/developer`、`/developer/resources`、`/developer/policies`。旧的 `/system/developer` 系列地址以及 `/admin/permissions`、`/admin/policy-resources`、`/admin/policies` 仍支持跳转。

已有部署先备份并上线兼容路由，在 backend 下执行 `./run.sh upgrade`、`./run.sh check-resources`。从 0013 升级时仅更新三条匹配内置编码、类型和原路径且目标空闲的记录。标准菜单原本就在顶级，迁移保留原有父级关系和授权。企业自定义的分组、路径或同名冲突请按实际菜单复核。企业设备示例通过 `enterprise_merge_02` 合并历史分支。

如需回退，仅在无后续迁移的模板单头 0014 上执行 `uv run --no-sync alembic downgrade 0013_menu_paths`，核对备份和菜单路径后切回旧版前端。
