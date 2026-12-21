import os
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

BACKEND_ROOT = Path(__file__).resolve().parents[2]

TablePrefix = Annotated[str, Field(max_length=24, pattern=r"^(?:[a-z][a-z0-9_]*_)?$")]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_ROOT / "env" / ".env.dev",
        env_file_encoding="utf-8",
        case_sensitive=False,
        hide_input_in_errors=True,
        extra="ignore",
    )

    config_locked_keys: list[str] = Field(default_factory=list, description="部署锁定的配置键")
    mail_encryption_key: SecretStr | None = Field(None, description="邮件凭据独立加密密钥")
    smtp_allowed_endpoints: list[str] = Field(
        default_factory=list, description="允许的 SMTP 主机与端口"
    )
    avatar_dir: Path = BACKEND_ROOT / "var" / "avatars"
    storage_local_root: Path = BACKEND_ROOT / "static" / "upload"
    storage_local_instances: dict[str, Path] = Field(
        default_factory=dict, description="额外本地存储实例"
    )
    storage_default: str = "local"
    file_max_size_mb: int = 20
    image_max_size_mb: int = 5
    avatar_max_size_mb: int = 2
    file_temp_retention_hours: int = 24
    file_recycle_retention_days: int = 30
    app_name: str = "FastAPI Template"
    environment: str = "dev"
    assets_enabled: bool = Field(True, description="启用资产管理业务示例")
    asset_data_scope: Literal["all", "self"] = Field(
        "all", description="资产示例可见范围：全公司或本人创建"
    )
    api_docs_enabled: bool | None = Field(None, description="是否公开 API 文档，生产环境默认关闭")
    forwarded_allow_ips: str = Field("127.0.0.1", description="可信反向代理地址")
    trust_isolated_proxy_network: bool = Field(False, description="仅允许隔离网络中信任全部代理")

    @property
    def production(self) -> bool:
        return self.environment.strip().lower() not in ("dev", "test", "development", "testing")

    @property
    def serve_docs(self) -> bool:
        return not self.production if self.api_docs_enabled is None else self.api_docs_enabled

    permission_resource_sync_mode: Literal["auto", "check"] = Field(
        "auto", description="开发环境启动时自动同步或只读检查权限资源"
    )

    @property
    def check_resources_on_startup(self) -> bool:
        return self.environment != "dev" or self.permission_resource_sync_mode == "check"

    debug: bool = False
    database_host: str = "127.0.0.1"
    database_port: int = 3306
    database_user: str = "root"
    database_password: SecretStr
    database_name: str = "app_db"
    database_table_prefix: TablePrefix = Field(
        "", description="业务表物理前缀，非空时以小写字母开头、下划线结尾"
    )
    db_pool_size: int = 10
    db_max_overflow: int = 10

    redis_url: str

    admin_jwt_secret_key: SecretStr
    admin_jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"
    admin_jwt_issuer: str
    admin_jwt_audience: str
    admin_access_token_minutes: int = 15
    admin_refresh_token_days: int = 1

    user_jwt_secret_key: SecretStr
    user_jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"
    user_jwt_issuer: str
    user_jwt_audience: str
    user_access_token_minutes: int = 30
    user_refresh_token_days: int = 7
    user_registration_enabled: bool = False

    login_rate_limit: int = 10
    login_rate_window_seconds: int = 60
    admin_login_max_failures: int = 5
    admin_login_lock_minutes: int = 15
    cors_origins: list[str] = Field(default_factory=list)
    audit_retention_days: int = Field(default=180, ge=1, description="审计日志保留天数")
    log_level: str = "INFO"

    @field_validator(
        "admin_jwt_secret_key",
        "user_jwt_secret_key",
        mode="after",
    )
    @classmethod
    def validate_jwt_secret(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < 32:
            raise ValueError("JWT secret keys must contain at least 32 characters")
        return value

    @field_validator("database_name")
    @classmethod
    def validate_database_name(cls, value: str) -> str:
        if not value.replace("_", "").isalnum():
            raise ValueError("DATABASE_NAME may contain only letters, numbers, and underscores")
        return value

    @property
    def database_url(self) -> URL:
        return URL.create(
            drivername="mysql+asyncmy",
            username=self.database_user,
            password=self.database_password.get_secret_value(),
            host=self.database_host,
            port=self.database_port,
            database=self.database_name,
            query={"charset": "utf8mb4", "init_command": "SET SESSION time_zone = '+08:00'"},
        )


@lru_cache
def get_settings() -> Settings:
    env_file = Path(os.getenv("APP_ENV_FILE", BACKEND_ROOT / "env" / ".env.dev"))
    from app.core.production import check_production

    settings = Settings(_env_file=env_file, _env_file_encoding="utf-8")
    check_production(settings)
    return settings
