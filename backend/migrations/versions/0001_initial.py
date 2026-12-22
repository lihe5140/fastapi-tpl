"""单企业管理后台首版数据库结构。"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

from app.database.base import table_name

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        table_name("admin_account"),
        sa.Column(
            "id", sa.BigInteger(), autoincrement=True, nullable=False, comment="管理员主键 ID"
        ),
        sa.Column("username", sa.String(length=64), nullable=False, comment="管理员登录名"),
        sa.Column(
            "password_hash", sa.String(length=255), nullable=False, comment="管理员密码哈希值"
        ),
        sa.Column("email", sa.String(length=128), nullable=True, comment="管理员邮箱"),
        sa.Column("mobile", sa.String(length=32), nullable=True, comment="管理员手机号"),
        sa.Column(
            "status",
            sa.String(length=16),
            nullable=False,
            comment="账号状态：active 启用，disabled 禁用",
        ),
        sa.Column(
            "session_version",
            sa.Integer(),
            server_default="0",
            nullable=False,
            comment="管理员会话版本",
        ),
        sa.Column(
            "must_change_password",
            sa.Boolean(),
            server_default="0",
            nullable=False,
            comment="下次登录必须更改密码",
        ),
        sa.Column(
            "password_changed_at", sa.DateTime(), nullable=True, comment="最近一次修改密码的时间"
        ),
        sa.Column("last_login_at", sa.DateTime(), nullable=True, comment="最近一次登录时间"),
        sa.Column(
            "last_login_ip", sa.String(length=45), nullable=True, comment="最近一次登录 IP 地址"
        ),
        sa.Column("failed_login_count", sa.Integer(), nullable=False, comment="连续登录失败次数"),
        sa.Column("locked_until", sa.DateTime(), nullable=True, comment="账号锁定截止时间"),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="账号创建时间"),
        sa.Column("updated_at", sa.DateTime(), nullable=False, comment="账号最后更新时间"),
        sa.Column("deleted_at", sa.DateTime(), nullable=True, comment="软删除时间；为空表示未删除"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_admin_account")),
        sa.UniqueConstraint("username", name="uq_admin_account_username"),
        comment="后台管理员账号",
    )
    op.create_table(
        table_name("admin_api_resources"),
        sa.Column("id", sa.BigInteger(), nullable=False, comment="资源主键 ID"),
        sa.Column("code", sa.String(length=128), nullable=False, comment="稳定权限编码"),
        sa.Column("module", sa.String(length=64), nullable=False, comment="所属业务模块"),
        sa.Column("group_name", sa.String(length=100), nullable=False, comment="资源分组"),
        sa.Column("name", sa.String(length=128), nullable=False, comment="资源名称"),
        sa.Column("method", sa.String(length=16), nullable=False, comment="请求方法"),
        sa.Column(
            "path",
            sa.String(length=255, collation="ascii_bin"),
            nullable=False,
            comment="接口路径模板",
        ),
        sa.Column("description", sa.String(length=500), nullable=False, comment="资源说明"),
        sa.Column("sort", sa.Integer(), nullable=False, comment="显示顺序"),
        sa.Column(
            "status",
            sa.String(length=16),
            nullable=False,
            comment="资源状态：active 正常，inactive 已失效",
        ),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="创建时间"),
        sa.Column("updated_at", sa.DateTime(), nullable=False, comment="最后更新时间"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_admin_api_resources")),
        sa.UniqueConstraint("code", name="uq_api_resource_code"),
        sa.UniqueConstraint("method", "path", name="uq_api_resource_route"),
        comment="管理端可授权 API 目录",
    )
    op.create_table(
        table_name("admin_menu"),
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False, comment="菜单主键 ID"),
        sa.Column(
            "parent_id", sa.BigInteger(), nullable=True, comment="父级菜单 ID；为空表示顶级菜单"
        ),
        sa.Column(
            "code",
            sa.String(length=64, collation="ascii_bin"),
            nullable=False,
            comment="菜单编码，用于匹配静态路由和 Casbin 菜单权限",
        ),
        sa.Column("name", sa.String(length=64), nullable=False, comment="菜单名称"),
        sa.Column("path", sa.String(length=255), nullable=True, comment="前端路由路径"),
        sa.Column("icon", sa.String(length=100), nullable=True, comment="Ant Design 图标名称"),
        sa.Column(
            "menu_type",
            sa.String(length=16),
            server_default=sa.text("'menu'"),
            nullable=False,
            comment="菜单类型：catalog 目录，menu 页面菜单，link 外部链接",
        ),
        sa.Column(
            "is_visible",
            sa.Boolean(),
            server_default=sa.text("1"),
            nullable=False,
            comment="是否在动态菜单中显示",
        ),
        sa.Column("external_url", sa.String(length=512), nullable=True, comment="外部链接地址"),
        sa.Column(
            "target", sa.String(length=16), nullable=True, comment="链接打开方式，例如 _blank"
        ),
        sa.Column(
            "hide_children_in_menu",
            sa.Boolean(),
            server_default=sa.text("0"),
            nullable=False,
            comment="是否在 ProLayout 菜单中隐藏子菜单",
        ),
        sa.Column(
            "flat_menu",
            sa.Boolean(),
            server_default=sa.text("0"),
            nullable=False,
            comment="是否隐藏当前项并将子菜单提升到同级",
        ),
        sa.Column(
            "hide_in_breadcrumb",
            sa.Boolean(),
            server_default=sa.text("0"),
            nullable=False,
            comment="是否在面包屑中隐藏",
        ),
        sa.Column("component", sa.String(length=255), nullable=True, comment="前端页面组件路径"),
        sa.Column(
            "permission_path", sa.String(length=255), nullable=True, comment="关联的 API 权限路径"
        ),
        sa.Column(
            "permission_method", sa.String(length=16), nullable=True, comment="关联的 API HTTP 方法"
        ),
        sa.Column(
            "sort_order", sa.Integer(), nullable=False, comment="同级菜单排序值，值越小越靠前"
        ),
        sa.Column(
            "status",
            sa.String(length=16),
            nullable=False,
            comment="菜单状态：active 启用，disabled 禁用",
        ),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="创建时间"),
        sa.Column("updated_at", sa.DateTime(), nullable=False, comment="最后更新时间"),
        sa.ForeignKeyConstraint(
            ["parent_id"],
            [table_name("admin_menu") + ".id"],
            name=op.f("fk_admin_menu_parent_id_admin_menu"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_admin_menu")),
        sa.UniqueConstraint("code", name="uq_admin_menu_code"),
        comment="后台菜单",
    )
    op.create_index(
        "ix_admin_menu_parent_sort",
        table_name("admin_menu"),
        ["parent_id", "sort_order"],
        unique=False,
    )
    op.create_table(
        table_name("admin_role"),
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False, comment="角色主键 ID"),
        sa.Column("remark", sa.String(length=500), nullable=True, comment="角色备注"),
        sa.Column("name", sa.String(length=64), nullable=False, comment="角色显示名称"),
        sa.Column("code", sa.String(length=64), nullable=False, comment="角色唯一编码"),
        sa.Column(
            "status",
            sa.String(length=16),
            nullable=False,
            comment="角色状态：active 启用，disabled 禁用",
        ),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="角色创建时间"),
        sa.Column("updated_at", sa.DateTime(), nullable=False, comment="角色最后更新时间"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_admin_role")),
        sa.UniqueConstraint("code", name="uq_admin_role_code"),
        comment="后台管理员角色",
    )
    op.create_table(
        table_name("casbin_rule"),
        sa.Column(
            "id", sa.Integer(), autoincrement=True, nullable=False, comment="策略规则主键 ID"
        ),
        sa.Column(
            "ptype",
            sa.String(length=16, collation="ascii_bin"),
            nullable=False,
            comment="Casbin 规则类型：p 表示权限策略，g 表示角色关系",
        ),
        sa.Column(
            "v0",
            sa.String(length=255, collation="ascii_bin"),
            nullable=False,
            comment="规则字段 v0：策略主体或角色成员",
        ),
        sa.Column(
            "v1",
            sa.String(length=255, collation="ascii_bin"),
            nullable=False,
            comment="规则字段 v1：策略资源或目标角色",
        ),
        sa.Column(
            "v2",
            sa.String(length=255, collation="ascii_bin"),
            nullable=False,
            comment="规则字段 v2：策略操作",
        ),
        sa.Column(
            "v3",
            sa.String(length=255, collation="ascii_bin"),
            nullable=False,
            comment="规则扩展字段 v3",
        ),
        sa.Column(
            "v4",
            sa.String(length=255, collation="ascii_bin"),
            nullable=False,
            comment="规则扩展字段 v4",
        ),
        sa.Column(
            "v5",
            sa.String(length=255, collation="ascii_bin"),
            nullable=False,
            comment="规则扩展字段 v5",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_casbin_rule")),
        sa.UniqueConstraint("ptype", "v0", "v1", "v2", "v3", "v4", "v5", name="uq_casbin_rule"),
        comment="Casbin 权限策略规则",
    )
    op.create_index(
        "ix_casbin_rule_ptype_v0", table_name("casbin_rule"), ["ptype", "v0"], unique=False
    )
    op.create_table(
        table_name("policy_revision"),
        sa.Column("id", sa.Integer(), nullable=False, comment="版本记录主键 ID"),
        sa.Column("version", sa.BigInteger(), nullable=False, comment="当前策略版本号"),
        sa.Column("updated_at", sa.DateTime(), nullable=False, comment="策略版本最后更新时间"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_policy_revision")),
        comment="Casbin 权限策略版本",
    )
    op.create_table(
        table_name("sys_config"),
        sa.Column("config_key", sa.String(length=128), nullable=False, comment="分组.字段"),
        sa.Column("group_code", sa.String(length=48), nullable=False, comment="配置组编码"),
        sa.Column("config_value", sa.JSON(), nullable=False, comment="配置值"),
        sa.Column("updated_by", sa.BigInteger(), nullable=False, comment="最后修改管理员 ID"),
        sa.Column("updated_at", sa.DateTime(), nullable=False, comment="更新时间"),
        sa.PrimaryKeyConstraint("config_key", name=op.f("pk_sys_config")),
        comment="企业运行参数覆盖值",
    )
    op.create_index(
        op.f("ix_sys_config_group_code"), table_name("sys_config"), ["group_code"], unique=False
    )
    op.create_table(
        table_name("sys_config_history"),
        sa.Column("id", sa.BigInteger(), nullable=False, comment="变更记录 ID"),
        sa.Column("group_code", sa.String(length=48), nullable=False, comment="配置组编码"),
        sa.Column("revision", sa.BigInteger(), nullable=False, comment="变更后版本号"),
        sa.Column("operation", sa.String(length=16), nullable=False, comment="保存或恢复默认值"),
        sa.Column("before_value", sa.JSON(), nullable=False, comment="修改前的变更字段"),
        sa.Column("after_value", sa.JSON(), nullable=False, comment="修改后的变更字段"),
        sa.Column("operator_id", sa.BigInteger(), nullable=False, comment="操作管理员 ID"),
        sa.Column("operator_name", sa.String(length=64), nullable=False, comment="操作账号"),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="修改时间"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sys_config_history")),
        sa.UniqueConstraint("group_code", "revision", name="uq_config_group_revision"),
        comment="配置组变更历史",
    )
    op.create_table(
        table_name("sys_config_revision"),
        sa.Column("group_code", sa.String(length=48), nullable=False, comment="配置组编码"),
        sa.Column("version", sa.BigInteger(), nullable=False, comment="当前版本号"),
        sa.PrimaryKeyConstraint("group_code", name=op.f("pk_sys_config_revision")),
        comment="配置组并发版本",
    )
    op.create_table(
        table_name("sys_dict_type"),
        sa.Column("name", sa.String(length=64), nullable=False, comment="字典名称"),
        sa.Column("code", sa.String(length=64), nullable=False, comment="字典编码"),
        sa.Column("value_type", sa.String(length=16), nullable=False, comment="值类型"),
        sa.Column("id", sa.BigInteger(), nullable=False, comment="主键"),
        sa.Column("is_builtin", sa.Boolean(), nullable=False, comment="是否内置"),
        sa.Column("status", sa.String(length=16), nullable=False, comment="启用状态"),
        sa.Column("sort_order", sa.Integer(), nullable=False, comment="排序值"),
        sa.Column("remark", sa.String(length=255), nullable=False, comment="备注"),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="创建时间"),
        sa.Column("updated_at", sa.DateTime(), nullable=False, comment="更新时间"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sys_dict_type")),
        sa.UniqueConstraint("code", name=op.f("uq_sys_dict_type_code")),
        comment="字典类型",
    )
    op.create_table(
        table_name("sys_file"),
        sa.Column("id", sa.BigInteger(), nullable=False, comment="文件 ID"),
        sa.Column("file_code", sa.String(length=64), nullable=False, comment="对外文件标识"),
        sa.Column("original_name", sa.String(length=255), nullable=False, comment="原始文件名"),
        sa.Column("object_key", sa.String(length=255), nullable=False, comment="存储对象键"),
        sa.Column("storage_type", sa.String(length=32), nullable=False, comment="存储驱动"),
        sa.Column("storage_name", sa.String(length=64), nullable=False, comment="存储实例"),
        sa.Column("extension", sa.String(length=16), nullable=False, comment="扩展名"),
        sa.Column("mime_type", sa.String(length=128), nullable=False, comment="实际内容类型"),
        sa.Column("size", sa.BigInteger(), nullable=False, comment="文件字节数"),
        sa.Column("sha256", sa.String(length=64), nullable=False, comment="文件摘要"),
        sa.Column("category", sa.String(length=32), nullable=False, comment="文件分类"),
        sa.Column("visibility", sa.String(length=16), nullable=False, comment="访问级别"),
        sa.Column("uploader_type", sa.String(length=16), nullable=False, comment="上传人类型"),
        sa.Column("uploader_id", sa.BigInteger(), nullable=True, comment="上传人 ID"),
        sa.Column("status", sa.String(length=24), nullable=False, comment="文件状态"),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="上传时间"),
        sa.Column("updated_at", sa.DateTime(), nullable=False, comment="更新时间"),
        sa.Column("deleted_at", sa.DateTime(), nullable=True, comment="回收时间"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sys_file")),
        sa.UniqueConstraint("file_code", name=op.f("uq_sys_file_file_code")),
        sa.UniqueConstraint("storage_name", "object_key", name=op.f("uq_sys_file_storage_name")),
        comment="私有文件元数据",
    )
    op.create_index(
        "ix_file_cleanup", table_name("sys_file"), ["status", "deleted_at"], unique=False
    )
    op.create_index(
        "ix_file_owner",
        table_name("sys_file"),
        ["uploader_type", "uploader_id", "status", "created_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_sys_file_category"), table_name("sys_file"), ["category"], unique=False
    )
    op.create_table(
        table_name("sys_login_log"),
        sa.Column(
            "id", sa.BigInteger(), autoincrement=True, nullable=False, comment="登录日志主键 ID"
        ),
        sa.Column(
            "account_type",
            sa.String(length=16),
            nullable=False,
            comment="账号类型：admin 管理员，user 用户",
        ),
        sa.Column("account_id", sa.BigInteger(), nullable=True, comment="关联账号 ID"),
        sa.Column(
            "username", sa.String(length=191), nullable=False, comment="登录时使用的账号标识"
        ),
        sa.Column("login_type", sa.String(length=32), nullable=False, comment="登录方式"),
        sa.Column("event_type", sa.String(length=32), nullable=False, comment="登录事件类型"),
        sa.Column("status", sa.String(length=16), nullable=False, comment="登录结果状态"),
        sa.Column("fail_reason", sa.String(length=255), nullable=True, comment="登录失败原因"),
        sa.Column("ip", sa.String(length=45), nullable=True, comment="客户端 IP 地址"),
        sa.Column("user_agent", sa.String(length=512), nullable=True, comment="客户端 User-Agent"),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="登录事件发生时间"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sys_login_log")),
        comment="登录审计日志",
    )
    op.create_index(
        "ix_sys_login_account_created",
        table_name("sys_login_log"),
        ["account_type", "account_id", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_sys_login_created_at", table_name("sys_login_log"), ["created_at"], unique=False
    )
    op.create_table(
        table_name("sys_operation_log"),
        sa.Column(
            "id", sa.BigInteger(), autoincrement=True, nullable=False, comment="操作日志主键 ID"
        ),
        sa.Column(
            "account_type",
            sa.String(length=16),
            nullable=False,
            comment="操作账号类型：admin 管理员，user 用户",
        ),
        sa.Column("account_id", sa.BigInteger(), nullable=False, comment="操作账号 ID"),
        sa.Column("username", sa.String(length=64), nullable=False, comment="操作账号名称"),
        sa.Column("module", sa.String(length=64), nullable=False, comment="业务模块名称"),
        sa.Column("operation", sa.String(length=64), nullable=False, comment="操作类型"),
        sa.Column("description", sa.String(length=255), nullable=True, comment="操作说明"),
        sa.Column("request_method", sa.String(length=16), nullable=False, comment="HTTP 请求方法"),
        sa.Column("request_path", sa.String(length=512), nullable=False, comment="HTTP 请求路径"),
        sa.Column("request_params", mysql.JSON(), nullable=True, comment="请求参数摘要"),
        sa.Column("response_status", sa.Integer(), nullable=False, comment="HTTP 响应状态码"),
        sa.Column("ip", sa.String(length=45), nullable=True, comment="客户端 IP 地址"),
        sa.Column("user_agent", sa.String(length=512), nullable=True, comment="客户端 User-Agent"),
        sa.Column("duration_ms", sa.Integer(), nullable=False, comment="请求处理耗时，单位毫秒"),
        sa.Column("result", sa.String(length=16), nullable=False, comment="操作结果"),
        sa.Column("error_message", sa.Text(), nullable=True, comment="错误信息"),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="操作发生时间"),
        sa.Column("request_id", sa.String(64), nullable=True, comment="请求追踪 ID"),
        sa.Column("business_id", sa.String(64), nullable=True, comment="业务对象标识"),
        sa.Column("request_body", mysql.JSON(), nullable=True, comment="脱敏请求载荷"),
        sa.Column("changes", mysql.JSON(), nullable=True, comment="脱敏字段变更"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sys_operation_log")),
        comment="后台操作审计日志",
    )
    op.create_index("ix_operation_request_id", table_name("sys_operation_log"), ["request_id"])
    op.create_index(
        "ix_operation_module_business", table_name("sys_operation_log"), ["module", "business_id"]
    )
    op.create_index(
        "ix_sys_operation_account_created",
        table_name("sys_operation_log"),
        ["account_type", "account_id", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_sys_operation_created_at", table_name("sys_operation_log"), ["created_at"], unique=False
    )
    op.create_table(
        table_name("user_account"),
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False, comment="用户主键 ID"),
        sa.Column("mobile", sa.String(length=32), nullable=True, comment="用户手机号"),
        sa.Column("email", sa.String(length=128), nullable=True, comment="用户邮箱"),
        sa.Column(
            "status",
            sa.String(length=16),
            nullable=False,
            comment="账号状态：active 启用，disabled 禁用",
        ),
        sa.Column(
            "session_version",
            sa.Integer(),
            server_default="0",
            nullable=False,
            comment="客户端会话版本",
        ),
        sa.Column(
            "must_change_password",
            sa.Boolean(),
            server_default="0",
            nullable=False,
            comment="是否必须修改密码",
        ),
        sa.Column("password_changed_at", sa.DateTime(), nullable=True, comment="最近设置密码时间"),
        sa.Column("registered_at", sa.DateTime(), nullable=False, comment="用户注册时间"),
        sa.Column("last_login_at", sa.DateTime(), nullable=True, comment="最近一次登录时间"),
        sa.Column(
            "last_login_ip", sa.String(length=45), nullable=True, comment="最近一次登录 IP 地址"
        ),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="账号创建时间"),
        sa.Column("updated_at", sa.DateTime(), nullable=False, comment="账号最后更新时间"),
        sa.Column("deleted_at", sa.DateTime(), nullable=True, comment="软删除时间；为空表示未删除"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_account")),
        sa.UniqueConstraint("email", name="uq_user_account_email"),
        sa.UniqueConstraint("mobile", name="uq_user_account_mobile"),
        comment="用户账号",
    )
    op.create_table(
        table_name("admin_department"),
        sa.Column("id", sa.BigInteger(), nullable=False, comment="部门 ID"),
        sa.Column("parent_id", sa.BigInteger(), nullable=True, comment="上级部门 ID"),
        sa.Column(
            "parent_key",
            sa.BigInteger(),
            sa.Computed("IFNULL(parent_id, 0)", persisted=True),
            nullable=False,
            comment="同级唯一约束用父级键，顶级为零",
        ),
        sa.Column("name", sa.String(length=64), nullable=False, comment="部门名称"),
        sa.Column("code", sa.String(length=64), nullable=False, comment="全局唯一部门编码"),
        sa.Column("leader_id", sa.BigInteger(), nullable=True, comment="负责人账号 ID"),
        sa.Column("phone", sa.String(length=32), nullable=True, comment="联系电话"),
        sa.Column("email", sa.String(length=128), nullable=True, comment="联系邮箱"),
        sa.Column("sort_order", sa.Integer(), nullable=False, comment="同级排序"),
        sa.Column("status", sa.String(length=16), nullable=False, comment="部门状态"),
        sa.Column("remark", sa.String(length=500), nullable=True, comment="备注"),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="创建时间"),
        sa.Column("updated_at", sa.DateTime(), nullable=False, comment="更新时间"),
        sa.ForeignKeyConstraint(
            ["leader_id"],
            [table_name("admin_account") + ".id"],
            name=op.f("fk_admin_department_leader_id_admin_account"),
        ),
        sa.ForeignKeyConstraint(
            ["parent_id"],
            [table_name("admin_department") + ".id"],
            name=op.f("fk_admin_department_parent_id_admin_department"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_admin_department")),
        sa.UniqueConstraint("code", name=op.f("uq_admin_department_code")),
        sa.UniqueConstraint("parent_key", "name", name="uq_department_sibling_name"),
        comment="管理员部门",
    )
    op.create_index(
        op.f("ix_admin_department_leader_id"),
        table_name("admin_department"),
        ["leader_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_admin_department_parent_id"),
        table_name("admin_department"),
        ["parent_id"],
        unique=False,
    )
    op.create_table(
        table_name("asset"),
        sa.Column("id", sa.BigInteger(), nullable=False, comment="资产 ID"),
        sa.Column("name", sa.String(length=100), nullable=False, comment="资产名称"),
        sa.Column("category", sa.String(128), comment="资产分类字典值"),
        sa.Column(
            "status", sa.String(16), server_default="active", nullable=False, comment="资产状态"
        ),
        sa.Column("department_id", sa.BigInteger(), comment="归属部门 ID"),
        sa.Column("created_at", sa.DateTime(), comment="创建时间"),
        sa.Column("updated_at", sa.DateTime(), comment="更新时间"),
        sa.Column("created_by", sa.BigInteger(), comment="创建管理员 ID"),
        sa.Column("updated_by", sa.BigInteger(), comment="更新管理员 ID"),
        sa.Column("deleted_at", sa.DateTime(), comment="删除时间"),
        sa.ForeignKeyConstraint(
            ["department_id"],
            [table_name("admin_department") + ".id"],
            name=op.f("fk_asset_department_id_admin_department"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_asset")),
        comment="企业资产登记",
    )
    op.create_index("ix_asset_live", table_name("asset"), ["deleted_at", "id"])
    op.create_index("ix_asset_department", table_name("asset"), ["department_id"])
    op.create_index("ix_asset_owner", table_name("asset"), ["created_by", "deleted_at"])
    op.create_table(
        table_name("admin_refresh_token"),
        sa.Column(
            "id", sa.BigInteger(), autoincrement=True, nullable=False, comment="令牌记录主键 ID"
        ),
        sa.Column("account_id", sa.BigInteger(), nullable=False, comment="所属管理员账号 ID"),
        sa.Column("token_hash", sa.String(length=64), nullable=False, comment="刷新令牌哈希值"),
        sa.Column("token_family", sa.String(length=36), nullable=False, comment="令牌轮换族 ID"),
        sa.Column("expires_at", sa.DateTime(), nullable=False, comment="令牌过期时间"),
        sa.Column("revoked_at", sa.DateTime(), nullable=True, comment="令牌撤销时间"),
        sa.Column("replaced_by_id", sa.BigInteger(), nullable=True, comment="轮换后新令牌记录 ID"),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="令牌创建时间"),
        sa.Column(
            "created_ip", sa.String(length=45), nullable=True, comment="创建令牌时的客户端 IP"
        ),
        sa.Column(
            "user_agent",
            sa.String(length=512),
            nullable=True,
            comment="创建令牌时的客户端 User-Agent",
        ),
        sa.ForeignKeyConstraint(
            ["account_id"],
            [table_name("admin_account") + ".id"],
            name=op.f("fk_admin_refresh_token_account_id_admin_account"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["replaced_by_id"],
            [table_name("admin_refresh_token") + ".id"],
            name=op.f("fk_admin_refresh_token_replaced_by_id_admin_refresh_token"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_admin_refresh_token")),
        sa.UniqueConstraint("token_hash", name="uq_admin_refresh_token_hash"),
        comment="后台管理员刷新令牌",
    )
    op.create_index(
        "ix_admin_refresh_account_family",
        table_name("admin_refresh_token"),
        ["account_id", "token_family"],
        unique=False,
    )
    op.create_table(
        table_name("sys_dict_item"),
        sa.Column("dict_type_id", sa.BigInteger(), nullable=False, comment="字典类型 ID"),
        sa.Column("label", sa.String(length=64), nullable=False, comment="显示名称"),
        sa.Column("value", sa.String(length=128), nullable=False, comment="实际值"),
        sa.Column("color", sa.String(length=16), nullable=False, comment="标签颜色"),
        sa.Column("icon", sa.String(length=64), nullable=False, comment="图标"),
        sa.Column("is_default", sa.Boolean(), nullable=False, comment="是否默认"),
        sa.Column("id", sa.BigInteger(), nullable=False, comment="主键"),
        sa.Column("is_builtin", sa.Boolean(), nullable=False, comment="是否内置"),
        sa.Column("status", sa.String(length=16), nullable=False, comment="启用状态"),
        sa.Column("sort_order", sa.Integer(), nullable=False, comment="排序值"),
        sa.Column("remark", sa.String(length=255), nullable=False, comment="备注"),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="创建时间"),
        sa.Column("updated_at", sa.DateTime(), nullable=False, comment="更新时间"),
        sa.ForeignKeyConstraint(
            ["dict_type_id"],
            [table_name("sys_dict_type") + ".id"],
            name=op.f("fk_sys_dict_item_dict_type_id_sys_dict_type"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sys_dict_item")),
        sa.UniqueConstraint("dict_type_id", "value", name=op.f("uq_sys_dict_item_dict_type_id")),
        comment="字典项",
    )
    op.create_table(
        table_name("sys_file_reference"),
        sa.Column("id", sa.BigInteger(), nullable=False, comment="引用 ID"),
        sa.Column("file_id", sa.BigInteger(), nullable=False, comment="文件 ID"),
        sa.Column("business_type", sa.String(length=64), nullable=False, comment="业务类型"),
        sa.Column("business_id", sa.BigInteger(), nullable=False, comment="业务记录 ID"),
        sa.Column("field_name", sa.String(length=64), nullable=False, comment="引用字段"),
        sa.Column("sort_order", sa.Integer(), nullable=False, comment="排序"),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="绑定时间"),
        sa.ForeignKeyConstraint(
            ["file_id"],
            [table_name("sys_file") + ".id"],
            name=op.f("fk_sys_file_reference_file_id_sys_file"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sys_file_reference")),
        sa.UniqueConstraint(
            "file_id",
            "business_type",
            "business_id",
            "field_name",
            name=op.f("uq_sys_file_reference_file_id"),
        ),
        comment="文件业务引用",
    )
    op.create_index(
        "ix_file_business",
        table_name("sys_file_reference"),
        ["business_type", "business_id", "field_name"],
        unique=False,
    )
    op.create_table(
        table_name("user_auth_identity"),
        sa.Column(
            "id", sa.BigInteger(), autoincrement=True, nullable=False, comment="身份记录主键 ID"
        ),
        sa.Column("user_id", sa.BigInteger(), nullable=False, comment="所属用户账号 ID"),
        sa.Column(
            "identity_type",
            sa.String(length=32),
            nullable=False,
            comment="身份类型，例如邮箱、手机号",
        ),
        sa.Column("identifier", sa.String(length=191), nullable=False, comment="登录标识值"),
        sa.Column(
            "credential_hash", sa.String(length=255), nullable=True, comment="身份凭据哈希值"
        ),
        sa.Column("provider", sa.String(length=32), nullable=True, comment="身份认证提供方"),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="身份记录创建时间"),
        sa.Column("updated_at", sa.DateTime(), nullable=False, comment="身份记录最后更新时间"),
        sa.ForeignKeyConstraint(
            ["user_id"],
            [table_name("user_account") + ".id"],
            name=op.f("fk_user_auth_identity_user_id_user_account"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_auth_identity")),
        sa.UniqueConstraint(
            "identity_type", "identifier", name="uq_user_auth_identity_type_identifier"
        ),
        comment="用户登录身份凭据",
    )
    op.create_index(
        "ix_user_auth_identity_user_id", table_name("user_auth_identity"), ["user_id"], unique=False
    )
    op.create_table(
        table_name("user_profile"),
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False, comment="资料主键 ID"),
        sa.Column("user_id", sa.BigInteger(), nullable=False, comment="所属用户账号 ID"),
        sa.Column("nickname", sa.String(length=64), nullable=True, comment="用户昵称"),
        sa.Column("avatar", sa.String(length=512), nullable=True, comment="用户头像地址"),
        sa.Column("gender", sa.Integer(), nullable=True, comment="用户性别编码"),
        sa.Column("birthday", sa.Date(), nullable=True, comment="用户出生日期"),
        sa.Column("signature", sa.String(length=255), nullable=True, comment="用户个性签名"),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="资料创建时间"),
        sa.Column("updated_at", sa.DateTime(), nullable=False, comment="资料最后更新时间"),
        sa.ForeignKeyConstraint(
            ["user_id"],
            [table_name("user_account") + ".id"],
            name=op.f("fk_user_profile_user_id_user_account"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_profile")),
        sa.UniqueConstraint("user_id", name="uq_user_profile_user_id"),
        comment="用户资料",
    )
    op.create_table(
        table_name("user_refresh_token"),
        sa.Column(
            "id", sa.BigInteger(), autoincrement=True, nullable=False, comment="令牌记录主键 ID"
        ),
        sa.Column("account_id", sa.BigInteger(), nullable=False, comment="所属用户账号 ID"),
        sa.Column("token_hash", sa.String(length=64), nullable=False, comment="刷新令牌哈希值"),
        sa.Column("token_family", sa.String(length=36), nullable=False, comment="令牌轮换族 ID"),
        sa.Column("expires_at", sa.DateTime(), nullable=False, comment="令牌过期时间"),
        sa.Column("revoked_at", sa.DateTime(), nullable=True, comment="令牌撤销时间"),
        sa.Column("replaced_by_id", sa.BigInteger(), nullable=True, comment="轮换后新令牌记录 ID"),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="令牌创建时间"),
        sa.Column(
            "created_ip", sa.String(length=45), nullable=True, comment="创建令牌时的客户端 IP"
        ),
        sa.Column(
            "user_agent",
            sa.String(length=512),
            nullable=True,
            comment="创建令牌时的客户端 User-Agent",
        ),
        sa.ForeignKeyConstraint(
            ["account_id"],
            [table_name("user_account") + ".id"],
            name=op.f("fk_user_refresh_token_account_id_user_account"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["replaced_by_id"],
            [table_name("user_refresh_token") + ".id"],
            name=op.f("fk_user_refresh_token_replaced_by_id_user_refresh_token"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_refresh_token")),
        sa.UniqueConstraint("token_hash", name="uq_user_refresh_token_hash"),
        comment="用户刷新令牌",
    )
    op.create_index(
        "ix_user_refresh_account_family",
        table_name("user_refresh_token"),
        ["account_id", "token_family"],
        unique=False,
    )
    op.create_table(
        table_name("admin_profile"),
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False, comment="资料主键 ID"),
        sa.Column("admin_id", sa.BigInteger(), nullable=False, comment="关联的管理员账号 ID"),
        sa.Column("real_name", sa.String(length=64), nullable=True, comment="管理员真实姓名"),
        sa.Column("department_id", sa.BigInteger(), nullable=True, comment="所属部门 ID"),
        sa.Column("bio", sa.String(length=500), nullable=True, comment="个人简介"),
        sa.Column("position", sa.String(length=64), nullable=True, comment="管理员岗位"),
        sa.Column("avatar", sa.String(length=512), nullable=True, comment="管理员头像地址"),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="资料创建时间"),
        sa.Column("updated_at", sa.DateTime(), nullable=False, comment="资料最后更新时间"),
        sa.ForeignKeyConstraint(
            ["admin_id"],
            [table_name("admin_account") + ".id"],
            name=op.f("fk_admin_profile_admin_id_admin_account"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["department_id"],
            [table_name("admin_department") + ".id"],
            name=op.f("fk_admin_profile_department_id_admin_department"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_admin_profile")),
        sa.UniqueConstraint("admin_id", name="uq_admin_profile_admin_id"),
        comment="后台管理员资料",
    )
    op.create_index(
        op.f("ix_admin_profile_department_id"),
        table_name("admin_profile"),
        ["department_id"],
        unique=False,
    )

    op.create_table(
        table_name("user_management"),
        sa.Column(
            "user_id",
            sa.BigInteger(),
            sa.ForeignKey(table_name("user_account") + ".id", ondelete="CASCADE"),
            primary_key=True,
            autoincrement=False,
            comment="用户 ID",
        ),
        sa.Column("remark", sa.String(500), comment="内部管理备注"),
        sa.Column("disabled_reason", sa.String(255), comment="当前停用原因"),
        sa.Column("disabled_at", sa.DateTime(), comment="当前停用时间"),
        sa.Column("disabled_by", sa.BigInteger(), comment="停用管理员 ID"),
        sa.Column("updated_by", sa.BigInteger(), nullable=False, comment="最后操作管理员 ID"),
        sa.Column("created_at", sa.DateTime(), nullable=False, comment="创建时间"),
        sa.Column("updated_at", sa.DateTime(), nullable=False, comment="更新时间"),
        comment="用户内部管理信息",
    )


def downgrade() -> None:
    # 按依赖逆序删除，外键所用索引随表一起删除。
    op.drop_table(table_name("user_management"))
    op.drop_table(table_name("admin_profile"))
    op.drop_table(table_name("user_refresh_token"))
    op.drop_table(table_name("user_profile"))
    op.drop_table(table_name("user_auth_identity"))
    op.drop_table(table_name("sys_file_reference"))
    op.drop_table(table_name("sys_dict_item"))
    op.drop_table(table_name("admin_refresh_token"))
    op.drop_table(table_name("asset"))
    op.drop_table(table_name("admin_department"))
    op.drop_table(table_name("user_account"))
    op.drop_table(table_name("sys_operation_log"))
    op.drop_table(table_name("sys_login_log"))
    op.drop_table(table_name("sys_file"))
    op.drop_table(table_name("sys_dict_type"))
    op.drop_table(table_name("sys_config_revision"))
    op.drop_table(table_name("sys_config_history"))
    op.drop_table(table_name("sys_config"))
    op.drop_table(table_name("policy_revision"))
    op.drop_table(table_name("casbin_rule"))
    op.drop_table(table_name("admin_role"))
    op.drop_table(table_name("admin_menu"))
    op.drop_table(table_name("admin_api_resources"))
    op.drop_table(table_name("admin_account"))
