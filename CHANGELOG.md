# 模板变更记录

## 0.2.1（待发布）

- [开发工具独立为顶级模块](docs/deployment_and_upgrade.md#0014_developer-独立开发工具)。页面迁至 `/developer/resources` 和 `/developer/policies`，保留旧链接、菜单编码及授权。

- 管理端路由按页面目录拆分，认证、系统管理及审计日志迁移至 `/auth`、`/system`、`/logs`，保留旧链接。已有安装请执行 [0013 菜单路径迁移](docs/deployment_and_upgrade.md#0013_menu_paths-前端路由调整)。企业扩展入口移至 `config/routes/business.ts`，恢复演练支持包含部门数据的生成列。

- 本地上传默认目录调整为 `backend/static/upload`。已有部署请[保留旧路径或迁移文件](docs/file_management.md)。Swagger UI 和 ReDoc 改用 `backend/static/swagger` 内的本地资源。

- 增加[契约基线、静态检查、企业设备台账示例和跨版本恢复演练](docs/stage_checks.md)。默认模板无新增表、菜单或授权。

- 将开发阶段的 Alembic 历史整理为一条 `0001_initial` 初始迁移。已有开发库可在核对表结构后更新迁移记录。[开发库迁移说明](docs/deployment_and_upgrade.md#已有开发库)
- 调整开发模式默认布局及管理表格间距。经典侧边布局在面包屑右侧显示管理员菜单和语言切换。
- 补充资产登记及下级菜单的图标显示，调整账号密码登录页样式。

## 0.2.0

- 新增管理员自行改密、临时密码重置、全部设备会话撤销和相应审计。后台创建的账号首次登录须改密。
- 新增资产登记示例，提供分页、名称筛选、登记表单和独立的读取、写入与菜单权限。
- 支持构建时设置企业名称、标识和登录标题。头像菜单的“关于系统”、页脚和 OpenAPI 显示本次模板版本。
- 增加按保留天数预览、清理审计记录的命令，以及全新安装和旧版升级的 CI 检查。

## 0.1.0

已有双账号认证、Casbin 角色与菜单授权、管理员管理、审计日志及健康检查。模板版本独立于上游 Ant Design Pro 及各依赖的版本。
