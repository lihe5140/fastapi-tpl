import smtplib
import ssl
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from cryptography.fernet import Fernet
from fastapi import HTTPException
from pydantic import SecretStr

from app.core.config import get_settings
from app.modules.shared.mail.config import Mail, prepare
from app.modules.shared.mail.service import send_mail


class MailTests(IsolatedAsyncioTestCase):
    def setUp(self):
        self.settings = get_settings().model_copy(
            update={
                "mail_encryption_key": SecretStr(Fernet.generate_key().decode()),
                "smtp_allowed_endpoints": ["smtp.example.com:465", "smtp.example.com:587"],
            }
        )
        self.config = Mail(
            enabled=True,
            smtp_host="smtp.example.com",
            username="service",
            sender_email="sender@example.com",
            reply_to="reply@example.com",
        )
        self.token = prepare(
            self.settings, Mail().model_dump(), self.config.model_dump(), "", "test-secret", False
        )

    async def send(self):
        await send_mail(
            self.settings, self.config, self.token, "test@example.com", "测试主题", "测试正文"
        )

    async def test_implicit_tls(self):
        with patch("smtplib.SMTP_SSL") as smtp:
            await self.send()
            self.assertEqual(smtp.call_args.args, ("smtp.example.com", 465))
            self.assertTrue(smtp.call_args.kwargs["context"].check_hostname)
            client = smtp.return_value
            client.login.assert_called_once_with("service", "test-secret")
            message = client.send_message.call_args.args[0]
            self.assertEqual(message["To"], "test@example.com")
            self.assertEqual(message["Reply-To"], "reply@example.com")
            self.assertEqual(message["Subject"], "测试主题")
            client.close.assert_called_once()

    async def test_starttls_must_succeed_before_login(self):
        self.config.encryption = "STARTTLS"
        self.config.smtp_port = 587
        with patch("smtplib.SMTP") as smtp:
            client = smtp.return_value
            client.starttls.side_effect = ssl.SSLError("untrusted")
            with self.assertRaises(HTTPException) as caught:
                await self.send()
            self.assertEqual(caught.exception.status_code, 502)
            client.login.assert_not_called()
            client.close.assert_called_once()

    async def test_recheck_endpoint_and_key(self):
        with patch("smtplib.SMTP_SSL") as smtp:
            self.settings.smtp_allowed_endpoints = []
            with self.assertRaises(HTTPException):
                await self.send()
            self.settings.smtp_allowed_endpoints = ["smtp.example.com:465"]
            self.settings.mail_encryption_key = None
            with self.assertRaises(HTTPException):
                await self.send()
            smtp.assert_not_called()

    async def test_auth_error_redacted(self):
        with patch("smtplib.SMTP_SSL") as smtp:
            client = smtp.return_value
            client.login.side_effect = smtplib.SMTPAuthenticationError(535, b"test-secret")
            with self.assertRaises(HTTPException) as caught:
                await self.send()
            self.assertNotIn("test-secret", caught.exception.detail)
            client.send_message.assert_not_called()
