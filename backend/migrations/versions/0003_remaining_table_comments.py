"""Add Chinese descriptions to the remaining application tables.

Revision ID: 0003_remaining_table_comments
Revises: 0002_admin_menu_comments
"""

from alembic import op
import sqlalchemy as sa


revision = "0003_remaining_table_comments"
down_revision = "0002_admin_menu_comments"
branch_labels = None
depends_on = None


# Each column entry is (name, existing type, nullable, Chinese comment, autoincrement).
TABLES = (
    (
        "admin_account",
        "后台管理员账号",
        (
            ("id", sa.BigInteger(), False, "管理员主键 ID", True),
            ("username", sa.String(length=64), False, "管理员登录名", False),
            ("password_hash", sa.String(length=255), False, "管理员密码哈希值", False),
            ("email", sa.String(length=128), True, "管理员邮箱", False),
            ("mobile", sa.String(length=32), True, "管理员手机号", False),
            (
                "status",
                sa.String(length=16),
                False,
                "账号状态：active 启用，disabled 禁用",
                False,
            ),
            (
                "password_changed_at",
                sa.DateTime(),
                True,
                "最近一次修改密码的时间",
                False,
            ),
            ("last_login_at", sa.DateTime(), True, "最近一次登录时间", False),
            ("last_login_ip", sa.String(length=45), True, "最近一次登录 IP 地址", False),
            ("failed_login_count", sa.Integer(), False, "连续登录失败次数", False),
            ("locked_until", sa.DateTime(), True, "账号锁定截止时间", False),
            ("created_at", sa.DateTime(), False, "账号创建时间", False),
            ("updated_at", sa.DateTime(), False, "账号最后更新时间", False),
            ("deleted_at", sa.DateTime(), True, "软删除时间；为空表示未删除", False),
        ),
    ),
    (
        "admin_profile",
        "后台管理员资料",
        (
            ("id", sa.BigInteger(), False, "资料主键 ID", True),
            ("admin_id", sa.BigInteger(), False, "关联的管理员账号 ID", False),
            ("real_name", sa.String(length=64), True, "管理员真实姓名", False),
            ("department_id", sa.BigInteger(), True, "部门 ID，预留字段", False),
            ("position", sa.String(length=64), True, "管理员岗位", False),
            ("avatar", sa.String(length=512), True, "管理员头像地址", False),
            ("created_at", sa.DateTime(), False, "资料创建时间", False),
            ("updated_at", sa.DateTime(), False, "资料最后更新时间", False),
        ),
    ),
    (
        "admin_refresh_token",
        "后台管理员刷新令牌",
        (
            ("id", sa.BigInteger(), False, "令牌记录主键 ID", True),
            ("account_id", sa.BigInteger(), False, "所属管理员账号 ID", False),
            ("token_hash", sa.String(length=64), False, "刷新令牌哈希值", False),
            ("token_family", sa.String(length=36), False, "令牌轮换族 ID", False),
            ("expires_at", sa.DateTime(), False, "令牌过期时间", False),
            ("revoked_at", sa.DateTime(), True, "令牌撤销时间", False),
            ("replaced_by_id", sa.BigInteger(), True, "轮换后新令牌记录 ID", False),
            ("created_at", sa.DateTime(), False, "令牌创建时间", False),
            ("created_ip", sa.String(length=45), True, "创建令牌时的客户端 IP", False),
            (
                "user_agent",
                sa.String(length=512),
                True,
                "创建令牌时的客户端 User-Agent",
                False,
            ),
        ),
    ),
    (
        "admin_role",
        "后台管理员角色",
        (
            ("id", sa.BigInteger(), False, "角色主键 ID", True),
            ("name", sa.String(length=64), False, "角色显示名称", False),
            ("code", sa.String(length=64), False, "角色唯一编码", False),
            (
                "status",
                sa.String(length=16),
                False,
                "角色状态：active 启用，disabled 禁用",
                False,
            ),
            ("created_at", sa.DateTime(), False, "角色创建时间", False),
            ("updated_at", sa.DateTime(), False, "角色最后更新时间", False),
        ),
    ),
    (
        "casbin_rule",
        "Casbin 权限策略规则",
        (
            ("id", sa.Integer(), False, "策略规则主键 ID", True),
            (
                "ptype",
                sa.String(length=16, collation="ascii_bin"),
                False,
                "Casbin 规则类型：p 表示权限策略，g 表示角色关系",
                False,
            ),
            (
                "v0",
                sa.String(length=255, collation="ascii_bin"),
                False,
                "规则字段 v0：策略主体或角色成员",
                False,
            ),
            (
                "v1",
                sa.String(length=255, collation="ascii_bin"),
                False,
                "规则字段 v1：策略资源或目标角色",
                False,
            ),
            (
                "v2",
                sa.String(length=255, collation="ascii_bin"),
                False,
                "规则字段 v2：策略操作",
                False,
            ),
            (
                "v3",
                sa.String(length=255, collation="ascii_bin"),
                False,
                "规则扩展字段 v3",
                False,
            ),
            (
                "v4",
                sa.String(length=255, collation="ascii_bin"),
                False,
                "规则扩展字段 v4",
                False,
            ),
            (
                "v5",
                sa.String(length=255, collation="ascii_bin"),
                False,
                "规则扩展字段 v5",
                False,
            ),
        ),
    ),
    (
        "policy_revision",
        "Casbin 权限策略版本",
        (
            ("id", sa.Integer(), False, "版本记录主键 ID", True),
            ("version", sa.BigInteger(), False, "当前策略版本号", False),
            ("updated_at", sa.DateTime(), False, "策略版本最后更新时间", False),
        ),
    ),
    (
        "sys_login_log",
        "登录审计日志",
        (
            ("id", sa.BigInteger(), False, "登录日志主键 ID", True),
            (
                "account_type",
                sa.String(length=16),
                False,
                "账号类型：admin 管理员，user 用户",
                False,
            ),
            ("account_id", sa.BigInteger(), True, "关联账号 ID", False),
            ("username", sa.String(length=191), False, "登录时使用的账号标识", False),
            ("login_type", sa.String(length=32), False, "登录方式", False),
            ("event_type", sa.String(length=32), False, "登录事件类型", False),
            ("status", sa.String(length=16), False, "登录结果状态", False),
            ("fail_reason", sa.String(length=255), True, "登录失败原因", False),
            ("ip", sa.String(length=45), True, "客户端 IP 地址", False),
            ("user_agent", sa.String(length=512), True, "客户端 User-Agent", False),
            ("created_at", sa.DateTime(), False, "登录事件发生时间", False),
        ),
    ),
    (
        "sys_operation_log",
        "后台操作审计日志",
        (
            ("id", sa.BigInteger(), False, "操作日志主键 ID", True),
            (
                "account_type",
                sa.String(length=16),
                False,
                "操作账号类型：admin 管理员，user 用户",
                False,
            ),
            ("account_id", sa.BigInteger(), False, "操作账号 ID", False),
            ("username", sa.String(length=64), False, "操作账号名称", False),
            ("module", sa.String(length=64), False, "业务模块名称", False),
            ("operation", sa.String(length=64), False, "操作类型", False),
            ("description", sa.String(length=255), True, "操作说明", False),
            ("request_method", sa.String(length=16), False, "HTTP 请求方法", False),
            ("request_path", sa.String(length=512), False, "HTTP 请求路径", False),
            ("request_params", sa.JSON(), True, "请求参数摘要", False),
            ("response_status", sa.Integer(), False, "HTTP 响应状态码", False),
            ("ip", sa.String(length=45), True, "客户端 IP 地址", False),
            ("user_agent", sa.String(length=512), True, "客户端 User-Agent", False),
            ("duration_ms", sa.Integer(), False, "请求处理耗时，单位毫秒", False),
            ("result", sa.String(length=16), False, "操作结果", False),
            ("error_message", sa.Text(), True, "错误信息", False),
            ("created_at", sa.DateTime(), False, "操作发生时间", False),
        ),
    ),
    (
        "user_account",
        "用户账号",
        (
            ("id", sa.BigInteger(), False, "用户主键 ID", True),
            ("mobile", sa.String(length=32), True, "用户手机号", False),
            ("email", sa.String(length=128), True, "用户邮箱", False),
            (
                "status",
                sa.String(length=16),
                False,
                "账号状态：active 启用，disabled 禁用",
                False,
            ),
            ("registered_at", sa.DateTime(), False, "用户注册时间", False),
            ("last_login_at", sa.DateTime(), True, "最近一次登录时间", False),
            ("last_login_ip", sa.String(length=45), True, "最近一次登录 IP 地址", False),
            ("created_at", sa.DateTime(), False, "账号创建时间", False),
            ("updated_at", sa.DateTime(), False, "账号最后更新时间", False),
            ("deleted_at", sa.DateTime(), True, "软删除时间；为空表示未删除", False),
        ),
    ),
    (
        "user_auth_identity",
        "用户登录身份凭据",
        (
            ("id", sa.BigInteger(), False, "身份记录主键 ID", True),
            ("user_id", sa.BigInteger(), False, "所属用户账号 ID", False),
            (
                "identity_type",
                sa.String(length=32),
                False,
                "身份类型，例如邮箱、手机号",
                False,
            ),
            ("identifier", sa.String(length=191), False, "登录标识值", False),
            ("credential_hash", sa.String(length=255), True, "身份凭据哈希值", False),
            ("provider", sa.String(length=32), True, "身份认证提供方", False),
            ("created_at", sa.DateTime(), False, "身份记录创建时间", False),
            ("updated_at", sa.DateTime(), False, "身份记录最后更新时间", False),
        ),
    ),
    (
        "user_profile",
        "用户资料",
        (
            ("id", sa.BigInteger(), False, "资料主键 ID", True),
            ("user_id", sa.BigInteger(), False, "所属用户账号 ID", False),
            ("nickname", sa.String(length=64), True, "用户昵称", False),
            ("avatar", sa.String(length=512), True, "用户头像地址", False),
            ("gender", sa.Integer(), True, "用户性别编码", False),
            ("birthday", sa.Date(), True, "用户出生日期", False),
            ("signature", sa.String(length=255), True, "用户个性签名", False),
            ("created_at", sa.DateTime(), False, "资料创建时间", False),
            ("updated_at", sa.DateTime(), False, "资料最后更新时间", False),
        ),
    ),
    (
        "user_refresh_token",
        "用户刷新令牌",
        (
            ("id", sa.BigInteger(), False, "令牌记录主键 ID", True),
            ("account_id", sa.BigInteger(), False, "所属用户账号 ID", False),
            ("token_hash", sa.String(length=64), False, "刷新令牌哈希值", False),
            ("token_family", sa.String(length=36), False, "令牌轮换族 ID", False),
            ("expires_at", sa.DateTime(), False, "令牌过期时间", False),
            ("revoked_at", sa.DateTime(), True, "令牌撤销时间", False),
            ("replaced_by_id", sa.BigInteger(), True, "轮换后新令牌记录 ID", False),
            ("created_at", sa.DateTime(), False, "令牌创建时间", False),
            ("created_ip", sa.String(length=45), True, "创建令牌时的客户端 IP", False),
            (
                "user_agent",
                sa.String(length=512),
                True,
                "创建令牌时的客户端 User-Agent",
                False,
            ),
        ),
    ),
)


def upgrade() -> None:
    for table_name, table_comment, columns in TABLES:
        op.execute(f"ALTER TABLE {table_name} COMMENT = '{table_comment}'")
        for name, column_type, nullable, comment, autoincrement in columns:
            op.alter_column(
                table_name,
                name,
                existing_type=column_type,
                existing_nullable=nullable,
                existing_server_default=None,
                existing_autoincrement=autoincrement,
                comment=comment,
            )


def downgrade() -> None:
    for table_name, _table_comment, columns in TABLES:
        for name, column_type, nullable, _comment, autoincrement in columns:
            op.alter_column(
                table_name,
                name,
                existing_type=column_type,
                existing_nullable=nullable,
                existing_server_default=None,
                existing_autoincrement=autoincrement,
                comment=None,
            )
        op.execute(f"ALTER TABLE {table_name} COMMENT = ''")
