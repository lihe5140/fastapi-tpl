"""运行配置白名单。组定义同时供表单、服务端校验和权限注册使用。"""

from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field

from app.core.config import Settings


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
    registration_enabled: bool = Field(
        False, title="开放客户端注册", description="关闭后已注册用户仍可登录，不影响管理员账号"
    )


class Log(Parameters):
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


@dataclass(frozen=True)
class Group:
    code: str
    label: str
    model: type[Parameters]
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
    Group("basic", "基础配置", Basic, {}),
    Group("security", "登录限制", Security, {k: k for k in Security.model_fields}),
    Group("user", "用户注册", User, {"registration_enabled": "user_registration_enabled"}),
    Group("log", "日志保留", Log, {k: "audit_retention_days" for k in Log.model_fields}),
)


GROUPS = (BASIC, SECURITY, USER, LOG)


def validate_groups(settings: Settings) -> None:
    keys: set[str] = set()
    for group in GROUPS:
        group.defaults(settings)
        keys.update(f"{group.code}.{name}" for name in group.model.model_fields)
    unknown = set(settings.config_locked_keys) - keys
    if unknown:
        raise ValueError(f"未知的部署锁定配置项: {sorted(unknown)}")
