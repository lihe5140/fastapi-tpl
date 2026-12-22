"""运行配置白名单。组定义同时供表单、服务端校验和权限注册使用。"""

from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.core.config import Settings
from app.modules.shared.mail.config import SECRET, Mail


class Parameters(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


class Basic(Parameters):
    system_name: str = Field(
        "", max_length=64, title="系统名称", description="留空使用部署时的品牌名称"
    )
    login_title: str = Field(
        "", max_length=64, title="登录页标题", description="留空时跟随系统名称"
    )
    login_description: str = Field(
        "",
        max_length=180,
        title="登录页描述",
        description="显示在登录页标题下方",
        json_schema_extra={"widget": "textarea"},
    )
    footer_enabled: bool = Field(False, title="显示页脚", description="控制后台与登录页的页脚显示")
    copyright: str = Field(
        "", max_length=128, title="版权信息", description="留空显示系统名称和年份"
    )
    icp_number: str = Field("", max_length=64, title="ICP备案号", description="选填，显示在页脚")
    police_number: str = Field(
        "", max_length=64, title="公安备案号", description="选填，显示在页脚"
    )


# Basic 仅声明允许匿名访问的字段，内部字段只能添加到子类。
class BasicSettings(Basic):
    pass


class Security(Parameters):
    login_rate_limit: int = Field(
        10,
        ge=1,
        le=100,
        title="请求次数上限",
        description="限制同一 IP 和账号在窗口内的认证请求次数",
    )
    login_rate_window_seconds: int = Field(
        60,
        ge=1,
        le=3600,
        title="限流窗口",
        description="已开始的窗口沿用原到期时间",
        json_schema_extra={"unit": "秒"},
    )
    admin_login_max_failures: int = Field(
        5, ge=3, le=10, title="连续失败上限", description="管理员连续输错密码达到此次数后锁定账号"
    )
    admin_login_lock_minutes: int = Field(
        15,
        ge=5,
        le=1440,
        title="账号锁定时长",
        description="仅对新的管理员账号锁定生效",
        json_schema_extra={"unit": "分钟"},
    )


class User(Parameters):
    admin_creation_enabled: bool = Field(
        False,
        title="允许后台新增用户",
        description="独立于客户端自主注册，开启后仍需新增用户权限",
    )
    registration_enabled: bool = Field(
        False, title="开放客户端注册", description="关闭后已注册用户仍可登录，不影响管理员账号"
    )


class Log(Parameters):
    mask_mobile: bool = Field(
        True,
        title="手机号脱敏",
        description="登录与操作日志中间 4 位替换为 ****，关闭后新增日志可能保存完整手机号",
    )
    mask_email: bool = Field(
        True,
        title="邮箱脱敏",
        description="邮箱用户名中间 4 位替换为 ****，保留域名。关闭后新增日志可能保存完整邮箱",
    )
    record_body: bool = Field(
        True, title="记录请求载荷", description="仅记录业务模块允许的字段，关闭后保留历史数据"
    )
    record_changes: bool = Field(
        True, title="记录字段变更", description="记录允许字段的变更前后值，独立于请求载荷开关"
    )
    body_limit_kb: int = Field(
        16,
        ge=1,
        le=16,
        title="载荷大小上限",
        description="超过上限仅保存截断标记",
        json_schema_extra={"unit": "KB"},
    )
    changes_limit_kb: int = Field(
        32,
        ge=1,
        le=32,
        title="变更大小上限",
        description="超过上限仅保存截断标记",
        json_schema_extra={"unit": "KB"},
    )
    login_retention_days: int = Field(
        180,
        ge=1,
        le=3650,
        title="登录日志保留时间",
        description="下次执行日志清理命令时生效",
        json_schema_extra={"unit": "天"},
    )
    operation_retention_days: int = Field(
        180,
        ge=1,
        le=3650,
        title="操作日志保留时间",
        description="缩短保留期限前请先备份审计记录",
        json_schema_extra={"unit": "天"},
    )


class Upload(Parameters):
    enabled: bool = Field(True, title="启用上传", description="同时控制文件库与个人头像上传")
    storage_default: str = Field(
        "local", title="默认存储", description="仅影响新文件，原实例必须保留"
    )
    file_max_size_mb: int = Field(
        20,
        ge=1,
        le=50,
        title="单文件上限",
        description="所有格式的总上限",
        json_schema_extra={"unit": "MB"},
    )
    image_max_size_mb: int = Field(
        5,
        ge=1,
        le=10,
        title="图片上限",
        description="同时受单文件上限限制",
        json_schema_extra={"unit": "MB"},
    )
    avatar_max_size_mb: int = Field(
        2,
        ge=1,
        le=2,
        title="头像上限",
        description="同时受图片上限限制",
        json_schema_extra={"unit": "MB"},
    )
    batch_limit: int = Field(
        10, ge=1, le=20, title="单次选择数量", description="文件管理页每次选择的文件数量"
    )
    formats: list[Literal["jpg", "png", "webp", "txt", "csv"]] = Field(
        ["jpg", "png", "webp", "txt", "csv"],
        min_length=1,
        title="允许格式",
        description="JPG 包含 JPEG，头像仅接受已允许的图片格式",
    )
    image_quality: int = Field(
        85, ge=10, le=100, title="预览图质量", description="仅处理预览图，下载保留原件"
    )
    file_temp_retention_hours: int = Field(
        24,
        ge=1,
        le=720,
        title="临时保留时间",
        description="未绑定临时文件清理期限",
        json_schema_extra={"unit": "小时"},
    )
    file_recycle_retention_days: int = Field(
        30,
        ge=1,
        le=365,
        title="回收站保留",
        description="下次运行清理命令时生效",
        json_schema_extra={"unit": "天"},
    )


@dataclass(frozen=True)
class Group:
    code: str
    label: str
    model: type[BaseModel]
    env: dict[str, str]

    def defaults(self, settings: Settings) -> dict:
        return self.model.model_validate(
            {key: getattr(settings, source) for key, source in self.env.items()}
        ).model_dump()

    def locked(self, settings: Settings) -> set[str]:
        return {
            k for k in self.model.model_fields if f"{self.code}.{k}" in settings.config_locked_keys
        }


BASIC, SECURITY, USER, LOG = (
    Group("basic", "基础配置", BasicSettings, {}),
    Group("security", "登录限制", Security, {k: k for k in Security.model_fields}),
    Group("user", "用户注册", User, {"registration_enabled": "user_registration_enabled"}),
    Group(
        "log",
        "日志配置",
        Log,
        {k: "audit_retention_days" for k in Log.model_fields if k.endswith("_retention_days")},
    ),
)


UPLOAD = Group(
    "upload", "文件上传", Upload, {k: k for k in Upload.model_fields if k in Settings.model_fields}
)
MAIL = Group("mail", "邮件配置", Mail, {})
GROUPS = (BASIC, MAIL, SECURITY, USER, LOG, UPLOAD)


def validate_groups(settings: Settings) -> None:
    from app.infrastructure.storage.factory import instances

    if settings.storage_default not in instances(settings):
        raise ValueError("默认存储实例未配置")
    keys: set[str] = {f"mail.{SECRET}"}
    for group in GROUPS:
        group.defaults(settings)
        keys.update(f"{group.code}.{name}" for name in group.model.model_fields)
    unknown = set(settings.config_locked_keys) - keys
    if unknown:
        raise ValueError(f"未知的部署锁定配置项: {sorted(unknown)}")
