import re
from typing import Literal

from cryptography.fernet import Fernet, InvalidToken
from email_validator import EmailNotValidError, validate_email
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.config import Settings

SECRET = "smtp_password"


def address(value: str) -> str:
    try:
        return (
            validate_email(value, check_deliverability=False, allow_smtputf8=False).ascii_email
            or ""
        )
    except EmailNotValidError as exc:
        raise ValueError("请填写有效的邮箱地址") from exc


class Mail(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)

    enabled: bool = Field(False, title="启用邮件服务", description="关闭后保留已保存的 SMTP 配置")
    smtp_host: str = Field(
        "",
        max_length=253,
        title="SMTP 服务器",
        description="填写部署允许的服务器域名，不含协议和端口",
    )
    smtp_port: int = Field(
        465,
        ge=1,
        le=65535,
        title="SMTP 端口",
        description="通常 SSL/TLS 使用 465，STARTTLS 使用 587",
    )
    encryption: Literal["SSL/TLS", "STARTTLS"] = Field(
        "SSL/TLS",
        title="加密方式",
        description="强制验证服务器证书",
        json_schema_extra={"widget": "radio"},
    )
    username: str = Field(
        "",
        max_length=254,
        pattern=r"^[!-~]*$",
        title="登录账号",
        description="SMTP 服务商提供的登录账号",
    )
    sender_email: str = Field(
        "", max_length=254, title="发件人邮箱", description="使用服务商已授权的发件地址"
    )
    sender_name: str = Field(
        "企业管理后台",
        max_length=64,
        pattern=r"^[^\x00-\x1f\x7f]*$",
        title="发件人名称",
        description="显示在邮件发件人栏",
    )
    reply_to: str = Field(
        "", max_length=254, title="回复邮箱", description="选填，留空时回复至发件人邮箱"
    )
    timeout: int = Field(
        10,
        ge=3,
        le=30,
        title="连接超时",
        description="SMTP 网络操作超时",
        json_schema_extra={"unit": "秒"},
    )

    @field_validator("sender_email", "reply_to")
    @classmethod
    def valid_email(cls, value: str) -> str:
        return address(value) if value else ""

    @field_validator("smtp_host")
    @classmethod
    def valid_host(cls, value: str) -> str:
        if value and not all(
            re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?", label)
            for label in value.split(".")
        ):
            raise ValueError("SMTP 主机名无效")
        return value.lower()


def cipher(settings: Settings) -> Fernet:
    if settings.mail_encryption_key:
        try:
            return Fernet(settings.mail_encryption_key.get_secret_value())
        except ValueError:
            pass
    raise HTTPException(503, "请先配置有效的 MAIL_ENCRYPTION_KEY")


def check_endpoint(settings: Settings, values: dict) -> None:
    endpoint = f"{values['smtp_host']}:{values['smtp_port']}"
    if endpoint not in settings.smtp_allowed_endpoints:
        raise HTTPException(422, "SMTP 主机和端口未在部署允许列表中")


def decrypt(settings: Settings, token: str) -> str:
    try:
        return cipher(settings).decrypt(token.encode()).decode("ascii")
    except (InvalidToken, UnicodeError) as exc:
        raise HTTPException(503, "凭据不可用，请检查部署密钥或重新填写授权密码") from exc


def prepare(
    settings: Settings, before: dict, after: dict, token: str, password: str, reset: bool
) -> str:
    if reset:
        return ""
    if not isinstance(password, str) or not re.fullmatch(r"[ -~]{0,512}", password):
        raise HTTPException(422, "授权密码仅支持最多 512 个可打印 ASCII 字符")
    changed = any(
        before[k] != after[k] for k in ("smtp_host", "smtp_port", "username", "encryption")
    )
    if token and changed and not password:
        raise HTTPException(422, "变更服务器、端口、加密方式或账号时请重新输入授权密码")
    if after["enabled"] or password:
        if not all(after[k] for k in ("smtp_host", "username", "sender_email")):
            raise HTTPException(422, "请填写 SMTP 服务器、登录账号和发件人邮箱")
        check_endpoint(settings, after)
        if password:
            return cipher(settings).encrypt(password.encode()).decode()
        if not token:
            raise HTTPException(422, "请填写授权密码")
        decrypt(settings, token)
    return token
