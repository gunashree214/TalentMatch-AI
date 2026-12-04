import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
import jwt

from database.models import User


_development_jwt_secret: str | None = None


def get_jwt_secret() -> str:
    app_environment = os.getenv("APP_ENV", "development").strip().lower()
    secret = os.getenv("JWT_SECRET")
    if secret:
        if app_environment in {"prod", "production"} and len(secret.encode("utf-8")) < 32:
            raise RuntimeError("JWT_SECRET must be at least 32 bytes in production")
        return secret

    if app_environment in {"prod", "production"}:
        raise RuntimeError("JWT_SECRET must be configured in production")

    global _development_jwt_secret
    if _development_jwt_secret is None:
        _development_jwt_secret = secrets.token_hex(32)
    return _development_jwt_secret


def get_jwt_algorithm() -> str:
    return os.getenv("JWT_ALGORITHM", "HS256")


def hash_password(password: str) -> str:
    password_bytes = password.encode("utf-8")
    if len(password_bytes) > 72:
        raise ValueError("Password must not exceed 72 UTF-8 bytes")

    return bcrypt.hashpw(password_bytes, bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed_password: str) -> bool:
    try:
        password_bytes = password.encode("utf-8")
        if len(password_bytes) > 72:
            return False
        return bcrypt.checkpw(password_bytes, hashed_password.encode("utf-8"))
    except (ValueError, TypeError, AttributeError):
        return False


def create_access_token(user: User) -> str:
    now = datetime.now(timezone.utc)
    expires_in = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
    payload = {
        "sub": str(user.user_id),
        "role": user.role,
        "email": user.email,
        "iat": now,
        "exp": now + timedelta(minutes=expires_in),
    }
    return jwt.encode(payload, get_jwt_secret(), algorithm=get_jwt_algorithm())


def decode_access_token(token: str) -> dict[str, Any]:
    return jwt.decode(
        token,
        get_jwt_secret(),
        algorithms=[get_jwt_algorithm()],
    )
