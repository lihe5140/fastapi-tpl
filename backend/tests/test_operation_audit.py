import json
import unittest

from app.modules.shared.config.registry import Log
from app.modules.shared.log.sanitizer import (
    TRUNCATED,
    bounded,
    clean,
    contact,
    operation_identity,
    payload,
    summary,
)


class OperationAuditTest(unittest.TestCase):
    def test_sensitive_fields_are_removed_or_masked_before_storage(self):
        private = {
            "password": "private",
            "refreshToken": "private",
            "authorization": "private",
            "cookie": "private",
            "accessKey": "private",
            "smtp_secret": "private",
        }
        contact = {"mobile": "13800138000", "email": "reader@example.com"}
        source = {"items": [private, contact]}
        body, changes = payload(Log().model_dump(), source, {"items": []}, source)
        self.assertEqual(changes["after"], body)
        for raw in ("private", *contact.values()):
            self.assertNotIn(raw, json.dumps([body, changes]))
        self.assertEqual(body["items"][1]["mobile"], "138****8000")
        self.assertEqual(
            summary(
                {
                    **private,
                    **contact,
                    "id": 2,
                    "external_url": "private",
                    "permissions": ["private"],
                }
            ),
            {"id": 2},
        )

    def test_contact_masking(self):
        for raw, masked in [
            ("13800138000", "138****8000"),
            ("abcdefgh@example.com", "ab****gh@example.com"),
            ("reader@example.com", "r****r@example.com"),
            ("abcde@example.com", "a****@example.com"),
            ("abc@example.com", "a****c@example.com"),
            ("ab@example.com", "a****@example.com"),
            ("a@example.com", "****@example.com"),
            ("admin", "admin"),
        ]:
            self.assertEqual(contact(raw, {}), masked)
            self.assertEqual(contact(masked, {}), masked)
        self.assertEqual(
            operation_identity("13800138000", "保存管理员 reader@example.com", {}),
            {"username": "138****8000", "description": "保存管理员 r****r@example.com"},
        )

    def test_independent_masking(self):
        original = {"mobile": "13800138000", "email": "reader@example.com"}
        for mobile in (True, False):
            for email in (True, False):
                config = Log(mask_mobile=mobile, mask_email=email).model_dump()
                expected = {
                    "mobile": "138****8000" if mobile else original["mobile"],
                    "email": "r****r@example.com" if email else original["email"],
                }
                body, changes = payload(config, {"items": [original]}, original, {})
                self.assertEqual(body["items"][0], expected)
                self.assertEqual(changes["before"], expected)
                self.assertEqual(clean(body, config), body)
                self.assertEqual(clean({"password": "secret"}, config), {"password": "***"})

    def test_limits(self):
        config = Log(body_limit_kb=1, changes_limit_kb=1).model_dump()
        data = {"name": "中" * 500}
        self.assertEqual(payload(config, data, {}, data), (TRUNCATED, TRUNCATED))
        self.assertEqual(len(bounded({"name": "a" * 2000}, 4096)["name"]), 1000)
        values = bounded({"ids": list(range(200))}, 4096)["ids"]
        self.assertEqual(len(values), 100)
        self.assertEqual(values[-1], TRUNCATED)
        self.assertNotIn("deep", str(bounded({"a": [[[[{"key": "deep"}]]]]}, 4096)))

    def test_only_changed_fields(self):
        old = {"status": "active", "name": "X"}
        new = {"status": "disabled", "name": "X"}
        self.assertEqual(
            payload(Log().model_dump(), None, old, new),
            (None, {"before": {"status": "active"}, "after": {"status": "disabled"}}),
        )
        self.assertEqual(payload(Log().model_dump(), None, new, new), (None, None))
        self.assertEqual(
            payload(Log(record_body=False, record_changes=False).model_dump(), new, old, new),
            (None, None),
        )
