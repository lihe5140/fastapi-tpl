import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Literal

import jwt
from pwdlib import PasswordHash

from app.core.config import Settings

password_hash = PasswordHash.recommended()


def hash_password(value: str) -> str:
    return password_hash.hash(value)


def verify_password(value: str, hashed: str) -> bool:
    try:
        return password_hash.verify(value, hashed)
    except Exception:
        return False


def hash_refresh_token(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def create_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def create_access_token(
    settings: Settings,
    account_type: Literal["admin", "user"],
    account_id: int,
    session_version: int = 0,
) -> str:
    if account_type == "admin":
        secret = settings.admin_jwt_secret_key.get_secret_value()
        algorithm = settings.admin_jwt_algorithm
        issuer = settings.admin_jwt_issuer
        audience = settings.admin_jwt_audience
        lifetime = settings.admin_access_token_minutes
    else:
        secret = settings.user_jwt_secret_key.get_secret_value()
        algorithm = settings.user_jwt_algorithm
        issuer = settings.user_jwt_issuer
        audience = settings.user_jwt_audience
        lifetime = settings.user_access_token_minutes

    now = datetime.now(UTC)
    payload = {
        "sub": str(account_id),
        "jti": str(uuid.uuid4()),
        "token_type": f"{account_type}_access",
        "iss": issuer,
        "aud": audience,
        "iat": now,
        "exp": now + timedelta(minutes=lifetime),
    }
    if account_type == "admin":
        payload["session_version"] = session_version
    return jwt.encode(payload, secret, algorithm=algorithm)


def decode_access_claims(settings: Settings, token: str, account_type: str) -> dict:
    if account_type == "admin":
        secret = settings.admin_jwt_secret_key.get_secret_value()
        algorithm = settings.admin_jwt_algorithm
        issuer = settings.admin_jwt_issuer
        audience = settings.admin_jwt_audience
    else:
        secret = settings.user_jwt_secret_key.get_secret_value()
        algorithm = settings.user_jwt_algorithm
        issuer = settings.user_jwt_issuer
        audience = settings.user_jwt_audience

    payload = jwt.decode(
        token,
        secret,
        algorithms=[algorithm],
        issuer=issuer,
        audience=audience,
        options={"require": ["sub", "exp", "iat", "jti", "token_type"]},
    )
    if payload.get("token_type") != f"{account_type}_access":
        raise jwt.InvalidTokenError("Wrong token type")
    return payload


def decode_access_token(settings: Settings, token: str, account_type: str) -> int:
    return int(decode_access_claims(settings, token, account_type)["sub"])
