# S0–S3 验收与复跑

对应[通用开发规范第 10 节](development_standards.md#10-分阶段路线)。2026-12-21 在开发工作区执行。当前模板为待发布的 0.2.1，未创建标签或发布产物。

本轮新增的容器演练、工作台和发布预检见[首版准备验收](release_readiness.md)。下文保留历史阶段的检查记录。

## 一次执行

要求完整 Git 历史，包含 `6739f767aaec1ed4fd3465f9713aa09c57e50679` 和 `db3d0343e865f075d63da81d2ddb0c33852c8c46`。使用 Linux、Python 3.12、uv、Node.js 22+、pnpm 10.30.3+、本机 MySQL 8 和独立测试 Redis。CI 用一次性容器，数据库账号需要建库、建表及删除演练库的权限。基线切换演练使用 dev 环境，MySQL 主机为 127.0.0.1 或 localhost。通过运行环境提供测试凭据，勿提交真实密钥。

```bash
# 仓库根目录，按环境调整绝对路径及测试 Redis
export APP_ENV_FILE="$PWD/backend/env/.env.dev.example"
export REDIS_URL=redis://127.0.0.1:6379/0
# 若使用示例文件，通过 CI 变量 DATABASE_PASSWORD 提供本机测试库密码
(cd backend && { test -x .venv/bin/python || uv venv --managed-python; } && ./run.sh sync)
(cd frontend-admin && pnpm install --frozen-lockfile && pnpm exec playwright install --with-deps chromium)
bash scripts/check_stages.sh
```

[统一入口](../scripts/check_stages.sh)支持单独执行 `static` 或 `upgrade`。全量模式还包含空库安装、模板前端类型检查、Biome、测试和生产构建。脚本遇错退出，CI 应保留退出码。安装冒烟默认使用 18236 端口，可用 SMOKE_PORT 覆盖。升级演练动态分配回环端口。

每轮独立创建随机名 `tpl_check_upgrade_*` 库，仅在 CREATE 成功后接管，结束时删除本次创建的库。安装使用既有 [check_install.sh](../scripts/check_install.sh) 的空库保护。上传文件放在临时目录。Redis 不执行全库清理。异常断电后应先核对遗留库归属，禁止通配删除。

CI 分别以空前缀和 `tpl_` 执行新装。升级演练使用独立临时库，验证旧 23 表同名基线补表、0002 至 0004 存量库切换、带前缀升级、改名预览和冲突保护，逐表比较切换前后的数据，并在一次性库验证回退至 base。历史企业夹具固定使用空前缀。

## S0 与 S1

- 初次基线提交 `57028de`，三处版本一致。当前模板迁移头为 `0002_user_username`，90 条路径、118 个操作、95 个 API 权限资源、24 个 ORM 表。开发库只读检查 created、updated、retired、revoked 均为 0。Alembic check 无待生成 DDL，客户端用户接口和权限变化见[升级说明](deployment_and_upgrade.md#客户端用户管理升级)。
- [公开基线](../backend/tests/template_contract.json)保存版本、迁移头、示例环境变量名、计数及契约摘要。修改契约时先查明差异，记录影响及迁移方案，再在 backend 执行 `uv run --no-sync python -m scripts.check_baseline --write` 并评审差异。常规 CI 只读。本地用临时文件模拟错误迁移头，确认检查返回非零。涉及现有授权时仍须按规范第 5 节在同库执行 check_contract 和只读资源检查。数据库快照留在仓库外。
- 本机 Python 3.12.16、Node 24.19.0、pnpm 11.24.0。Ruff 和 MyPy 通过，8 个后端单测通过。空库跑通迁移、初始化、资源失效与撤权、重复同步、首个管理员、服务启动及 HTTP 冒烟。覆盖两端登录与撤销、角色和部门、个人中心、用户、设置、文件、字典、审计等。前端 16 个测试文件、75 个测试通过，类型检查、Biome 和生产构建通过。邮件验证使用测试环境，未投递真实邮件。

路由重构后已复跑 `bash scripts/check_stages.sh`。额外使用 Chromium 验证 9 个旧业务地址跳转后保留查询参数和锚点，另对开发工具的五个历史地址复测顶级面包屑及查询参数，使用 `e2e/login.spec.ts` 验证工作台、带回跳地址的旧登录链接和强制改密三个场景。后者使用测试接口响应，真实登录和页面请求在独立开发库验证。

## S2 企业设备台账

[overlay.py](../examples/enterprise/overlay.py) 用独立临时副本模拟企业分支。装配点包含模型注册、路由、权限动作、菜单种子、架构测试、静态路由和页面。旧版适配仅在旧副本中生效。挂载点缺失或不唯一时须人工审核。默认模板与业务扩展分别构建，避免演示代码自动授权。

- [后端](../examples/enterprise/equipment/) 按全公司可见设计，权限 equipment.list 和 equipment.create 对应菜单 equipment 的 view、create 动作。设备名必填，编号有数据库唯一约束。新装由种子提供菜单，已有标准菜单的库通过[企业迁移](../examples/enterprise/enterprise_01.py)添加菜单。无 system（旧版 admin）根菜单的定制库需单独确认挂载方式。普通角色需显式授权。
- [前端](../examples/enterprise/index.tsx) 在 /equipment 展示分页及名称筛选，使用 DrawerForm 新增。Chromium 通过真实 API 验证只读员工无新增按钮、维护员重复提交编号后的输入保留。API 验证未登录 401、员工可读且写入 403、维护员新增 201 并留下审计、编号重复 409。
- 撤回示例时停止演练即可。若将扩展移植到企业仓库，应先停写、导出新增数据和授权，撤下入口，审核预计失效及撤权，再回退应用。企业迁移禁止直接降级删表。后续模板出现新迁移头时应审查并合并企业分支，禁止重写已部署的 revision。

## S3 升级与恢复

[演练脚本](../examples/enterprise/drill.py) 将结构变更与代码兼容分开验证。

1. 新基线在空库升级、回退至 base、再次升级并检查模型。验证旧链同名初版会被切换脚本拒绝。以下旧修订仅从 Git 取出用于演练。在 0011_department 插入用户和有效刷新记录，先升级到 0012_users，验证 0013_menu_paths、0014_developer 对原路径、定制路径、外链和路径冲突的处理，降级复核后升级到旧链末版，切换至新基线，补齐用户管理表并执行独立企业迁移。检查历史账号保留、默认值正确、旧用户刷新记录已撤销，模型与数据库一致。
2. 从重构前提交 6739f76 启动旧服务。预先撤销 operator 默认 logout 授权并递增策略版本。建立两组角色、管理员、客户端账号、品牌配置、设备记录及私有文件。停止服务后备份全部表结构、行和文件。
3. 在临时副本用 db3d034 升级至 enterprise_merge_02，核对旧企业结构。演练用合并前提交 `9fcff4a` 将旧企业链升级到 `enterprise_merge_audit`，再按完整模型校验并切换至企业基线 `enterprise_01`。通过 `enterprise_merge_username` 合并企业基线和模板迁移 `0002_user_username`，核对历史用户的用户名与首次修改机会。使用当前代码连续执行两次 upgrade head 和资源只读检查。逐行比对策略、菜单、策略版本和权限资源，核对 11 个内置菜单路径变化、11 项编码与对应授权变化、两个已退役和两个新增的用户权限资源、四项新增的资产权限。确认旧管理员及用户令牌在这次同结构重构后可用，两端令牌不可互用，旧数组和分页角色接口均工作。核对设备主键、数量、授权、品牌、文件 SHA-256 和浏览器行为。
4. 在另一个空库和新文件目录恢复备份，写入时排除 MySQL 生成列，由数据库自动重算部门 parent_key。比较全部表定义和行，启动旧服务复验。演练预设恢复时限 120 秒，停写快照内允许丢失 0 行。本次恢复用时 **2.38 秒**，25 张表的定义和全部行一致，私有文件摘要一致。本演练使用内存逻辑副本、临时文件及同进程保留的测试密钥，计时包括建库、恢复、旧服务启动与复验。生产部署仍需用实际规模、持久备份、独立密钥和同版本构建物测量恢复时间，并处理备份后的业务写入。

## 远端验收

[GitHub Actions](../.github/workflows/template.yml) 提供 frontend、backend、static、upgrade 四个任务。当前 origin 为 Gitee。可在 Gitee 的独立 Linux 流水线执行上方命令，开启完整历史检出，向合并规则绑定流水线结果。验收时在测试 PR 人为引入契约差异，确认失败禁止合并，复原后检查通过。本次未推送代码、修改远端保护规则或执行生产部署。
