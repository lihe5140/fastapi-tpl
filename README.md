# fastapi基础开发模版




现在，简单说一下我的需求：
我计划开发一个 中小企业开箱即用的 基于fastapi和AntdPro的管理后台的基础模版。
后续会有版本迭代的计划。
也就是说，需要版本需要更新。
结合这些需求，请帮我分析一下，现有的项目还需要哪些功能。

## 快速开始

本模板供单家企业部署。准备 MySQL 8、Redis、uv、Python 3.12.15 或更新的 3.12 补丁版、Node.js 22+ 和 pnpm 10.30.3+。从仓库根目录开始，在第一个终端运行：

```bash
cd backend
uv venv --managed-python
./run.sh sync
cp -n env/.env.dev.example env/.env.dev
chmod 600 env/.env.dev
```

填写 `env/.env.dev` 的 MySQL、Redis 连接信息，并分别生成两份 JWT 密钥。确保 MySQL 和 Redis 已启动，然后在同一终端运行：

```bash
./run.sh init
./run.sh admin-create --username admin
./run.sh dev
```

在第二个终端从仓库根目录运行：

```bash
cd frontend-admin
pnpm install --frozen-lockfile
pnpm dev
```

打开 `http://localhost:5096`，用刚创建的管理员登录，进入“资产登记”添加一条记录。要验证只读访问，在“管理员账号”创建员工，在“角色管理”将其绑定到一个角色，授予“查询当前管理员”“管理员退出登录”“查询资产”和“资产登记”菜单。员工首次登录修改密码后，可查看登记记录。

后端启动失败时先检查 MySQL、Redis 连接及配置文件路径。页面能打开但登录失败时，先访问 `http://127.0.0.1:8000/health/ready`，再检查前端 API 代理地址；返回 403 时检查角色的 API 方法和菜单编码。[生产部署、升级与恢复](docs/deployment_and_upgrade.md) · [资产模块与账号使用](docs/admin_operations.md) · [版本记录](CHANGELOG.md)
