# 文件管理与存储配置

## 使用入口

- 「系统配置 → 参数设置 → 文件上传」控制全公司上传开关、新写入的存储实例、格式、大小、单次选择数量、图片预览质量和保留期限。修改、恢复默认和查看历史沿用[参数设置](system_config.md)的权限及部署锁定规则。
- 「文件管理 → 文件列表」按文件名、上传日期、分类、存储实例查询本人文件。点击缩略图预览，详情展示文件标识、摘要、存储实例和业务引用。
- 「文件管理 → 回收站」显示本人已删除文件和保留天数。恢复只改变文件状态，不会重新设置个人头像。
- 「个人中心」上传新头像时创建私有文件及业务引用。更换或重置头像后，旧文件在没有其他引用时进入回收站。

角色管理分别授权文件查看、上传、预览、下载、移入回收站、查看回收站和恢复。即使授予全部文件操作权限，也只能访问本人上传的文件。个人头像继续使用原有本人接口，无需文件管理菜单。系统参数配置权限不会授予读取文件内容的能力。

## 上传规则

| 参数 | 初始值与说明 |
| --- | --- |
| 通用文件 | 20 MB，可在 1–50 MB 内调整 |
| 图片 | 5 MB，最大边长 4096 像素，仅静态 JPG、JPEG、PNG、WebP |
| 头像 | 2 MB，裁剪为 256 × 256 WebP |
| 文档 | UTF-8 TXT、CSV，CSV 要求各行列数一致 |
| 数量 | 每批默认 10 个，前端同时上传最多 3 个，后端每账号每分钟最多 60 次，包含头像 |
| 预览 | 按需生成最大边长 1280 像素的 WebP，默认质量 85，文件库下载保留原件 |
| 保留期限 | 临时文件 24 小时，回收站 30 天，实际删除时间取决于清理任务 |

图片、头像同时受更高层级的文件大小上限约束。关闭上传不影响已有文件读取或重置头像。当前未开放 PDF、Office、SVG、HTML、压缩包及任意二进制格式。格式检查不包含病毒扫描。批量上传逐项反馈进度和结果，取消会停止客户端请求，若服务端已经提交，请刷新列表核对后再重试。

## 部署与切换

在后端环境文件中配置持久化私有目录。以下示例提供两个独立的本地实例。

```dotenv
STORAGE_DEFAULT=local
STORAGE_LOCAL_ROOT=/data/admin/uploads
STORAGE_LOCAL_INSTANCES={"archive":"/data/admin/archive"}
AVATAR_DIR=/data/admin/legacy-avatars
FILE_MAX_SIZE_MB=20
IMAGE_MAX_SIZE_MB=5
AVATAR_MAX_SIZE_MB=2
FILE_TEMP_RETENTION_HOURS=24
FILE_RECYCLE_RETENTION_DAYS=30
```

已有部署如使用旧默认目录 `backend/var/uploads`，升级前请将 `STORAGE_LOCAL_ROOT` 设为旧目录的绝对路径，或停写后按原相对路径复制到新目录，核对文件摘要并验证下载。回退时保留切换后的新增文件。

未指定目录时，默认本地实例使用 `backend/static/upload`，旧头像使用 backend/var/avatars。多实例部署需共享相同的持久化卷和实例定义。不要将这些目录映射为公开静态资源。反向代理按允许上限另加 multipart 开销设置请求体限制，例如采用 20 MB 上限时，可为上传接口设置 Nginx 的 `client_max_body_size 21m;`。同时为请求临时目录预留空间。

重启后，新实例会出现在参数设置中。保存切换时会检查目标实例能否写入。旧文件根据各自的 storage_name 和 storage_type 读取、恢复或清理。存在历史记录时不要移除或重定向原实例。未知实例会报错。需要强制指定默认实例时将 `upload.storage_default` 加入 CONFIG_LOCKED_KEYS。

云存储扩展从 [Storage 协议](../backend/app/infrastructure/storage/base.py) 和 [实例工厂](../backend/app/infrastructure/storage/factory.py) 接入。阿里云 OSS、腾讯云 COS、MinIO 和 S3 尚未安装驱动。实现驱动后通过工厂注册命名实例，凭据保留在部署环境或密钥服务，验证实际上传、读取、删除和切换后再启用。当前读写以单文件字节为单位，尚未实现分片、断点续传或跨实例搬迁。

## 业务接入

[上传组件](../frontend-admin/src/components/FileUpload/index.tsx) 用于直接保存至个人文件库，onComplete 在一批中有上传成功时触发。后台接口前缀为 `/api/v1/admin/files`，一律使用登录令牌，前端请求统一经过 adminRequest。

| 请求 | 用途 |
| --- | --- |
| GET 根路径、GET /recycle | 分页获取文件列表和回收站 |
| GET /limits、POST /upload | 读取上传限制，使用 multipart 字段 file 单文件上传 |
| GET /{code}/detail、GET /{code}/references | 元数据和引用 |
| GET /{code}/preview、GET /{code}/download | 图片预览、附件下载 |
| DELETE /{code}、POST /{code}/restore | 移入回收站、恢复 |

业务层使用 file_code 标识文件，禁止将客户端提交的物理路径或业务 ID 直接作为授权依据。普通上传直接保存为 active。业务表单的临时上传入口尚未开放，未来接入时须在业务事务内锁定文件、检查所有权和状态、创建引用并激活。已有引用时移入回收站会返回 409。

## 迁移、清理和回退

备份数据库、旧头像及全部存储卷。核对企业自定义菜单未占用 /files、/files/list、/files/recycle。在 backend 目录指定目标 APP_ENV_FILE，执行 `./run.sh upgrade` 和 `./run.sh sync-resources`，重启后端并部署配套前端。0010_files 新增 sys_file、sys_file_reference 及文件菜单。

以下命令默认预览，确认范围和备份后才添加 `--apply`。

```bash
uv run --no-sync python -m scripts.import_avatars
uv run --no-sync python -m scripts.prune_files --limit 100
```

- 导入脚本复制仍由资料引用的标准旧头像，校验摘要并绑定引用。保留原 URL 和原文件，重复运行跳过已登记项。旧头像未导入前仍可通过个人中心读取。未引用的旧目录文件不会自动清理。
- 清理脚本按批重新核对状态和引用，处理过期回收项、未绑定临时文件及先前失败或中断的删除。物理删除成功后删除对应元数据，失败记录可在下次执行时重试。需自行在部署环境调度，保留期限到达不会自动触发任务。清理任务不会删除数据库未登记的孤立对象。
- 回退前停止写入并备份。旧代码只识别 AVATAR_DIR，因此要先将仍在使用的新头像按其 URL 文件名复制回该目录并校验，或一并恢复升级前的资料及头像备份。执行 `uv run --no-sync alembic downgrade 0009_dictionary` 会删除两张文件表和符合迁移条件的菜单，磁盘对象仍会保留。切回旧版本后同步权限资源，核对角色授权。
