# 部署、升级与恢复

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

## 0.1.0 升级到 0.2.0

- **代码合并。** 在企业仓库创建升级分支，获取模板上游，执行 `git fetch template --tags`，将已审核的发布提交合入升级分支。发布标签建立后可用 `git merge v0.2.0`；本次工作树的版本为待发布状态。先核对企业库是否已使用表名 `asset`、账号字段 `session_version` 或 `must_change_password`；遇到重名先在升级分支调整模型和迁移。检查前端静态路由、后端路由注册、授权资源清单和企业自有 Alembic 分支。若有多个迁移头，检查两个分支的 DDL 后创建合并迁移并在副本上验证。
- **升级前备份。** 停止应用写入和后台任务。示例使用 MySQL 客户端通过 `--login-path=adminbackup` 读取已配置的凭据。以 `mysqldump --login-path=adminbackup --single-transaction --no-tablespaces company_admin > before-upgrade.sql` 导出；在独立 MySQL 实例的空库用 `mysql --login-path=restorecheck company_admin < before-upgrade.sql` 恢复。检查 `alembic_version`、角色、业务表行数、定制菜单和已撤销授权，确认可恢复后继续。
- **部署。** 在新发布目录安装锁定依赖并构建品牌前端。停掉旧 API 实例，指定生产 `APP_ENV_FILE`，从新目录的 `backend/` 执行 `.venv/bin/alembic upgrade head`。将服务和静态目录同时切换到新版，再启动服务。生产升级只应用 Alembic 增量；重跑开发种子可能恢复企业撤销过的初始授权。
- **核对。** `0005_accounts_assets` 增加资产表和两个管理员账号字段。现有账号和旧令牌默认会话版本为 0。菜单非空且没有编码 `assets` 或路径 `/assets` 冲突时，迁移会增加顶级资产菜单；空菜单的已有部署可自行决定是否添加。角色的授权记录保持原值，由企业决定谁可读写资产。检查受限账号读写结果、菜单、企业页面和关于系统中的版本。新增配置 `AUDIT_RETENTION_DAYS` 默认 180，只有执行清理命令才删除记录。
- **恢复边界。** MySQL DDL 可分步提交，中途失败先检查实际表结构。升级后旧程序无法执行强制改密与会话版本校验，不能与新程序混合运行。首选停写后恢复升级前的数据库、配置及同版代码/静态产物；切换前导出并核对升级后新增的业务数据。恢复旧备份还可能恢复旧会话和旧密码，重新开放前轮换签名密钥、撤销恢复库中的刷新令牌并处理期间发生的密码重置。手动 downgrade 会删除资产表和新账号字段，保留可能已由企业编辑的菜单及授权，需逐项核实。

## 排障、审计与发布

- `/health/live` 表示进程存活，`/health/ready` 同时查询 MySQL、Redis。就绪返回 503 时从服务主机分别检查数据库连接与 Redis PING；连接被拒绝时检查 systemd 日志，应用也会在启动时校验依赖。
- 在浏览器网络面板获取响应头 `X-Request-ID`，执行 `journalctl -u enterprise-admin --since today | grep -F -- '请求ID'` 查找 API 请求记录。登录事件和管理操作可在后台“审计日志”查询。
- 在 `backend/` 指定生产 `APP_ENV_FILE` 后执行 `.venv/bin/python -m scripts.prune_logs` 预览过期条数，确认企业保留周期并备份后加 `--apply` 执行。定时任务可保存标准输出的 JSON（截止时间、各表行数和执行模式），作为清理记录。
- 发布前核对三处版本、变更记录和相邻版本升级结果。GitHub Actions 的根工作流覆盖新装、上一版升级和前端四项检查。若托管在其他平台，复用相同命令。发布负责人在检查通过的提交上创建 `vX.Y.Z` 标签，并将升级说明随标签发布。
