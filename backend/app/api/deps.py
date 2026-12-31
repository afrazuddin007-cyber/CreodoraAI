from typing import Any

from fastapi import Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer
from pymongo.database import Database

from app.core.config import settings
from app.core.ratelimit import verify_hits
from app.core.security import decode_access_token
from app.db.mongo import get_db


oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/auth/token", auto_error=False
)


def unauthorized(detail: str = "Login required.") -> HTTPException:
    return HTTPException(
        status_code=401,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: Database = Depends(get_db),
) -> dict[str, Any]:
    """The logged-in user, re-read from the database on every request,
    so a deactivated account loses access immediately."""

    if not token:
        raise unauthorized()

    try:
        payload = decode_access_token(token)
    except RuntimeError:
        raise HTTPException(
            status_code=500, detail="Server authentication is not configured."
        )

    if payload is None:
        raise unauthorized("Invalid or expired token.")

    user = db.users.find_one(
        {"user_id": payload["sub"]},
        {"_id": 0, "password_hash": 0},
    )

    if user is None or not user.get("active"):
        raise unauthorized("Invalid or expired token.")

    return user


def require_roles(*roles: str):
    def checker(user: dict = Depends(get_current_user)) -> dict:
        if user["role"] not in roles:
            raise HTTPException(
                status_code=403,
                detail="Your role is not allowed to do this."
            )

        return user

    return checker


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def verify_rate_limit(request: Request) -> None:
    allowed = verify_hits.hit(
        f"verify:{client_ip(request)}",
        settings.VERIFY_RATE_LIMIT_PER_MINUTE,
        60,
    )

    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="Too many verification requests. Try again in a minute.",
            headers={"Retry-After": "60"},
        )
