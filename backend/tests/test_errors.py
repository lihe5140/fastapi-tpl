import asyncio
import json
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from fastapi import HTTPException

from app.core.config import get_settings
from app.main import create_app


class ErrorTests(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        settings = get_settings().model_copy(
            update={
                "environment": "prod",
                "debug": False,
                "api_docs_enabled": False,
                "cors_origins": ["https://example.com"],
            }
        )
        with patch("app.main.get_settings", return_value=settings):
            self.api = create_app()

        @self.api.get("/unexpected")
        async def failing():
            raise RuntimeError("private-diagnostic")

        @self.api.get("/busy")
        async def busy():
            raise HTTPException(429, "稍后重试", headers={"Retry-After": "42"})

    async def request(self, path):
        messages = []

        async def receive():
            await asyncio.Event().wait()

        async def send(message):
            messages.append(message)

        await self.api(
            {
                "type": "http",
                "method": "GET",
                "path": path,
                "query_string": b"",
                "headers": [(b"origin", b"https://example.com"), (b"x-request-id", b"test_id")],
                "scheme": "https",
                "server": ("localhost", 443),
                "http_version": "1.1",
            },
            receive,
            send,
        )
        headers = dict(messages[0]["headers"])
        data = json.loads(b"".join(msg["body"] for msg in messages[1:]))
        self.assertEqual(headers[b"x-request-id"], b"test_id")
        self.assertEqual(data["request_id"], "test_id")
        self.assertEqual(headers[b"access-control-allow-origin"], b"https://example.com")
        return messages[0]["status"], headers, data

    async def test_unexpected(self):
        with self.assertLogs("fastapi_template", level="ERROR") as logs:
            status, _, data = await self.request("/unexpected")
        self.assertEqual(status, 500)
        self.assertEqual(data["code"], "INTERNAL_ERROR")
        self.assertNotIn("private-diagnostic", str(data) + str(logs.output))
        self.assertIn("test_id", str(logs.output))

    async def test_rate_limit(self):
        status, headers, data = await self.request("/busy")
        self.assertEqual(status, 429)
        self.assertEqual(headers[b"retry-after"], b"42")
        self.assertEqual(data["code"], "RATE_LIMITED")
