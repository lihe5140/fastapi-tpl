# 单机 Compose 部署与恢复

适用于单企业、单主机、内置 MySQL 8.4、Redis 7.4、API 和 Nginx 的安装。已有外部数据库、旧版开发库或自定义存储的项目，先看[手动部署与迁移](deployment_and_upgrade.md)。本脚本不负责跨版本升级 MySQL、Redis 或迁移外部对象存储。

查看[生产配置约束](api_and_business.md#生产启动检查)。Compose 的 API 只在隔离网络接受代理流量，配置了显式代理信任。不要把 API 端口直接发布到宿主机。对外服务需配置 HTTPS。可在 deploy/.env 设置 ASSETS_ENABLED 和 ASSET_DATA_SCOPE。升级会补建缺失的资产分类，权限变更仍需审核。

## 新装

需要 Linux、Bash、Python 3、GNU coreutils、Docker BuildKit 及支持 `up --wait` 和 `start --wait` 的 Compose 插件。仓库根目录执行以下命令。

```bash
./deploy/manage.sh configure
# 按需调整 deploy/.env 中的 COMPOSE_PROJECT_NAME 和 HTTP_PORT
./deploy/manage.sh install admin
./deploy/manage.sh status
./deploy/manage.sh check
```

- `configure` 以独占方式生成权限为 600 的配置文件，分别生成数据库、Redis、双端 JWT 和邮件加密密钥。请另存加密副本。不要将示例中的 GENERATE 原样用于部署。可设置 `TPL_ENV_FILE` 指向绝对路径。Compose 优先读取同名 shell 变量，请在干净环境执行。凭据变更须同步处理存量数据库和加密数据。
- 新装构建镜像，等待依赖健康，拒绝非空数据库、Redis 和文件目录。然后执行迁移、初始化、权限同步、模型检查和首次管理员创建。按提示输入两次独立强密码。若仅在管理员输入步骤中断，请执行 `./deploy/manage.sh admin admin` 后执行 `./deploy/manage.sh up`。
- 后端默认从包索引安装 requirements.txt 的锁定版本。镜像构建网络受限时，可在与镜像平台匹配的 Linux Python 3.12 环境执行下列命令。wheels 目录中一旦存在 wheel，构建会关闭 pip 在线索引，须保证依赖完整，更新时请换用新的空目录。前端依赖和基础镜像仍需网络或缓存。

```bash
(cd backend && uv run --no-sync --with pip python -m pip download --only-binary=:all: --no-deps -r requirements.txt -d wheels)
```

默认入口为 http://127.0.0.1:8080，仅 Web 绑定宿主机回环地址。Nginx 只代理 /api/，覆盖传入的 X-Forwarded-For，阻止通过静态路径获取上传文件和接口文档。API 信任容器网内转发头，不要映射 API 端口或接入不可信容器。对外开放前需配置 HTTPS，按实际可信上游还原客户端 IP 并复核限流与审计，否则多名用户可能共用代理 IP。请限制 Docker 管理权限，避免输出带有密钥的 Compose 配置。

## 表前缀

新装可在 `deploy/.env` 设 `DATABASE_TABLE_PREFIX=tpl_`。已有安装请按[切换说明](deployment_and_upgrade.md#数据库表前缀)先升级到最新版本并备份。以下示例使用默认配置路径，在仓库根目录执行。

```bash
docker compose --env-file deploy/.env stop web api
docker compose --env-file deploy/.env run --rm --no-deps api python -m scripts.rename_tables --to tpl_
# 核对预览后执行，仍使用当前前缀
docker compose --env-file deploy/.env run --rm --no-deps api python -m scripts.rename_tables --to tpl_ --apply
# 将 deploy/.env 中 DATABASE_TABLE_PREFIX 改为 tpl_，再检查和重建服务
./deploy/manage.sh up
```

## 备份与升级

```bash
./deploy/manage.sh backup
# 切换到目标版本源码，继续使用原项目名、配置文件和数据卷
./deploy/manage.sh upgrade
./deploy/manage.sh status
```

- 单独备份会暂停 Web 和 API，保存数据库、上传文件、头像和原 API 镜像版本，完成后重新启动。脚本使用专属目录 `deploy/backups/`，也可将 `TPL_BACKUP_DIR` 指向受保护的外部位置。保留原源码和镜像摘要。备份含敏感数据，须加密异地保管，SHA-256 只用于检验完整性。
- 升级自带一次停写备份，随后构建、执行 `alembic upgrade head`、检查模型与权限，通过后才启动新服务。不要预先覆盖旧镜像，不要并发部署。升级不运行种子脚本。外部写入者需另外暂停。预留停机窗口，构建或迁移失败会保持停机。
- 如果只有资源差异，请核对新增、改名、退役和撤权清单。确认变更符合预期后执行 `./deploy/manage.sh approve-resources`。遇到非预期差异先修复代码并复核，禁止直接同步。DDL 失败时 MySQL 可能已经部分提交，先核对修订号与表结构。仅在确定迁移完成后用 `./deploy/manage.sh up` 恢复服务。

## 恢复演练与回退

使用备份时的代码以及原密钥。在独立主机或全新 Compose 项目上恢复，保留原实例供核对。以下示例假设原配置在 deploy/.env。

```bash
export TPL_ENV_FILE="$HOME/tpl-restore.env"
install -m 600 deploy/.env "$TPL_ENV_FILE"
sed -i 's/^COMPOSE_PROJECT_NAME=.*/COMPOSE_PROJECT_NAME=tpl_restore/;s/^HTTP_PORT=.*/HTTP_PORT=18080/' "$TPL_ENV_FILE"
./deploy/manage.sh restore /absolute/path/to/backup
./deploy/manage.sh check
```

只接受可信备份。脚本校验 SHA-256 与 VERSION，拒绝非空目标。开发期间相同版本号可能对应不同提交，须人工核实原代码。数据库和本地私有文件分别恢复到新卷。Redis 不纳入备份，缓存和限流计数会重建。核对登录、受限角色、菜单、业务行数和私有文件内容后切流。原实例停写后如有新增数据，先核对和补录差异。不要对有数据的项目执行清卷命令。
