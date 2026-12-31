import time
from typing import Any

import bcrypt
import jwt

from app.core.config import settings


ALGORITHM = "HS256"
MIN_SECRET_LENGTH = 32


def hash_password(password: str) -> str:
    return bcrypt.hashpw(
        password.encode("utf-8"), bcrypt.gensalt()
    ).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(
            password.encode("utf-8"), password_hash.encode("utf-8")
        )
    except ValueError:
        return False


# Checked for unknown emails so response time doesn't reveal them.
DUMMY_HASH = hash_password("dummy-password-for-timing-only")


def _secret() -> str:
    secret = settings.JWT_SECRET

    if len(secret) < MIN_SECRET_LENGTH:
        raise RuntimeError(
            "JWT_SECRET must be set to at least 32 characters in .env"
        )

    return secret


def create_access_token(user: dict[str, Any]) -> tuple[str, int]:
    """Return (token, seconds_until_expiry)."""

    lifetime = settings.JWT_EXPIRE_MINUTES * 60
    now = int(time.time())

    token = jwt.encode(
        {
            "sub": user["user_id"],
            "role": user["role"],
            "iat": now,
            "exp": now + lifetime,
        },
        _secret(),
        algorithm=ALGORITHM,
    )

    return token, lifetime


def decode_access_token(token: str) -> dict[str, Any] | None:
    try:
        return jwt.decode(
            token,
            _secret(),
            algorithms=[ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
    except jwt.PyJWTError:
        return None
