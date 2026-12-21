"""SMTP 发送适配器，只允许证书校验的加密连接。"""

import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid

from fastapi import HTTPException
from starlette.concurrency import run_in_threadpool

from app.core.config import Settings
from app.modules.shared.mail.config import Mail, address, check_endpoint, decrypt


def deliver(config: Mail, password: str, message: EmailMessage) -> None:
    context = ssl.create_default_context()
    host, port = config.smtp_host, config.smtp_port
    client: smtplib.SMTP
    if config.encryption == "SSL/TLS":
        client = smtplib.SMTP_SSL(host, port, timeout=config.timeout, context=context)
    else:
        client = smtplib.SMTP(host, port, timeout=config.timeout)
    try:
        if config.encryption == "STARTTLS":
            client.starttls(context=context)
        client.login(config.username, password)
        client.send_message(message)
    finally:
        client.close()


async def send_mail(
    settings: Settings, config: Mail, token: str, recipient: str, subject: str, text: str
) -> None:
    if not config.enabled:
        raise HTTPException(409, "邮件服务未启用")
    check_endpoint(settings, config.model_dump())
    password = decrypt(settings, token)
    message = EmailMessage()
    message["From"] = formataddr((config.sender_name, config.sender_email))
    message["To"] = address(recipient)
    message["Date"] = formatdate(localtime=True)
    message["Message-ID"] = make_msgid(domain=config.sender_email.split("@")[-1])
    if config.reply_to:
        message["Reply-To"] = config.reply_to
    message["Subject"] = subject
    message.set_content(text)
    try:
        await run_in_threadpool(deliver, config, password, message)
    except smtplib.SMTPAuthenticationError as exc:
        raise HTTPException(502, "SMTP 认证失败，请检查账号及授权密码") from exc
    except ssl.SSLError as exc:
        raise HTTPException(502, "TLS 连接失败，请检查证书、端口与加密方式") from exc
    except TimeoutError as exc:
        raise HTTPException(504, "SMTP 连接或发送超时") from exc
    except smtplib.SMTPRecipientsRefused as exc:
        raise HTTPException(502, "SMTP 服务器拒绝收件地址") from exc
    except smtplib.SMTPNotSupportedError as exc:
        raise HTTPException(502, "SMTP 服务器不支持所选加密或认证方式") from exc
    except (OSError, ValueError) as exc:
        raise HTTPException(502, "邮件发送失败，请检查 SMTP 服务、发件地址和网络") from exc
