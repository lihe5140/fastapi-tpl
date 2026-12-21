from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from cryptography.fernet import Fernet
from pydantic import SecretStr

from app.core.config import get_settings
from app.core.production import check_directories, check_production
from app.main import app


class ProductionTests(TestCase):
    def setUp(self):
        self.settings = get_settings().model_copy(
            update=dict(
                environment="production",
                debug=False,
                api_docs_enabled=None,
                admin_jwt_secret_key=SecretStr("a" * 42),
                user_jwt_secret_key=SecretStr("b" * 42),
                database_password=SecretStr("test-only-db-secret"),
                redis_url="redis://:test-only@localhost:6379/0",
                forwarded_allow_ips="127.0.0.1",
                trust_isolated_proxy_network=False,
                cors_origins=["https://example.com"],
                mail_encryption_key=SecretStr(Fernet.generate_key().decode()),
            )
        )

    def test_production_defaults(self):
        check_production(self.settings)
        self.assertFalse(self.settings.serve_docs)
        self.assertTrue(self.settings.check_resources_on_startup)
        check_production(
            self.settings.model_copy(
                update={"forwarded_allow_ips": "*", "trust_isolated_proxy_network": True}
            )
        )

    def test_unsafe_settings(self):
        for field, value in [
            ("admin_jwt_secret_key", self.settings.user_jwt_secret_key),
            ("user_jwt_secret_key", SecretStr("replace-with-" + "x" * 40)),
            ("database_password", SecretStr("GENERATE")),
            ("redis_url", "redis://localhost:6379"),
            ("redis_url", "redis://:test-only@localhost:invalid"),
            ("debug", True),
            ("cors_origins", ["*"]),
            ("cors_origins", ["http://localhost"]),
            ("cors_origins", ["https://example.com/path"]),
            ("forwarded_allow_ips", "127.0.0.1,*"),
            ("mail_encryption_key", SecretStr("invalid")),
            ("login_rate_limit", 0),
        ]:
            with self.subTest(field=field), self.assertRaises(ValueError) as caught:
                check_production(self.settings.model_copy(update={field: value}))
            self.assertNotIn("test-only", str(caught.exception))

    def test_storage(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            settings = self.settings.model_copy(
                update=dict(
                    avatar_dir=root / "avatars",
                    storage_local_root=root / "upload",
                    storage_local_instances={},
                )
            )
            check_directories(settings)
            self.assertEqual(list(settings.avatar_dir.iterdir()), [])
            for path in (root, root / "upload/sub", Path("relative")):
                with self.assertRaises(ValueError):
                    check_directories(settings.model_copy(update={"avatar_dir": path}))
            (root / "existing").touch()
            with self.assertRaises(RuntimeError):
                check_directories(settings.model_copy(update={"avatar_dir": root / "existing"}))

    def test_error_schema(self):
        responses = app.openapi()["paths"]["/api/v1/admin/assets"]["get"]["responses"]
        for code in ("422", "default"):
            self.assertEqual(
                responses[code]["content"]["application/json"]["schema"]["$ref"],
                "#/components/schemas/ApiError",
            )
