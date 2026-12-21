"""部署检查不依赖业务模块，错误仅列出配置名。"""

from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit

from cryptography.fernet import Fernet

from app.core.config import BACKEND_ROOT, Settings


def check_production(settings: Settings) -> None:
    if not settings.production:
        return
    problems = []
    admin = settings.admin_jwt_secret_key.get_secret_value().strip()
    user = settings.user_jwt_secret_key.get_secret_value().strip()
    if admin == user or any(
        len(key) < 32 or key.startswith("replace-with-") for key in (admin, user)
    ):
        problems.append("ADMIN_JWT_SECRET_KEY / USER_JWT_SECRET_KEY")
    if settings.debug:
        problems.append("DEBUG")
    password = settings.database_password.get_secret_value().strip()
    if not password or password == "GENERATE" or password.startswith("replace-with-"):
        problems.append("DATABASE_PASSWORD")
    try:
        redis = urlsplit(settings.redis_url)
        if (
            redis.scheme not in ("redis", "rediss")
            or not redis.hostname
            or not redis.password
            or redis.password == "GENERATE"
            or redis.password.startswith("replace-with-")
        ):
            problems.append("REDIS_URL")
        elif redis.port == 0:
            problems.append("REDIS_URL")
    except ValueError:
        problems.append("REDIS_URL")
    for origin in settings.cors_origins:
        try:
            url = urlsplit(origin)
            if (
                url.scheme != "https"
                or not url.hostname
                or url.username is not None
                or "*" in origin
                or url.path
                or url.query
                or url.fragment
                or url.port == 0
            ):
                problems.append("CORS_ORIGINS")
                break
        except ValueError:
            problems.append("CORS_ORIGINS")
            break
    if settings.mail_encryption_key:
        try:
            key = settings.mail_encryption_key.get_secret_value()
            Fernet(key)
            if key in (admin, user):
                problems.append("MAIL_ENCRYPTION_KEY")
        except ValueError:
            problems.append("MAIL_ENCRYPTION_KEY")
    if (
        any(x.strip() == "*" for x in settings.forwarded_allow_ips.split(","))
        and not settings.trust_isolated_proxy_network
    ):
        problems.append("FORWARDED_ALLOW_IPS")
    if (
        min(
            settings.login_rate_limit,
            settings.login_rate_window_seconds,
            settings.admin_login_max_failures,
            settings.admin_login_lock_minutes,
            settings.admin_access_token_minutes,
            settings.user_access_token_minutes,
            settings.admin_refresh_token_days,
            settings.user_refresh_token_days,
        )
        <= 0
    ):
        problems.append("登录限流、锁定和令牌有效期必须为正数")
    if problems:
        raise ValueError("生产环境配置无效：" + "、".join(problems))


def check_directories(settings: Settings) -> None:
    if not settings.production:
        return
    roots = [
        settings.avatar_dir,
        settings.storage_local_root,
        *settings.storage_local_instances.values(),
    ]
    paths = [(BACKEND_ROOT / "static/swagger").resolve()]
    for path in roots:
        root = path.resolve()
        if not path.is_absolute() or any(
            root.is_relative_to(other) or other.is_relative_to(root) for other in paths
        ):
            raise ValueError("生产环境上传、头像和文档目录须为互不嵌套的独立绝对路径")
        paths.append(root)
    for root in paths[1:]:
        try:
            root.mkdir(mode=0o750, parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=root) as file:
                file.write(b"ok")
        except OSError as exc:
            raise RuntimeError("生产文件目录不可写，请检查挂载和运行账号权限") from exc
