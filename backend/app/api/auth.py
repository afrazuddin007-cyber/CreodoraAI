import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from pymongo.database import Database

from app.api.deps import client_ip, get_current_user
from app.core.config import settings
from app.core.ratelimit import login_failures
from app.core.security import create_access_token
from app.db.mongo import get_db
from app.services.audit import log_event
from app.services.users import authenticate, normalize_email


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


class LoginRequest(BaseModel):
    email: str
    password: str


def public_user(user: dict[str, Any]) -> dict[str, Any]:
    return {
        "user_id": user["user_id"],
        "email": user["email"],
        "role": user["role"],
        "issuer_name": user.get("issuer_name"),
    }


def do_login(
    db: Database, request: Request, email: str, password: str
) -> dict[str, Any]:

    key = f"login:{client_ip(request)}:{normalize_email(email)}"
    window = settings.LOGIN_LOCK_MINUTES * 60

    if login_failures.blocked(key, settings.LOGIN_MAX_FAILURES, window):
        raise HTTPException(
            status_code=429,
            detail="Too many failed attempts. Try again later.",
            headers={"Retry-After": str(window)},
        )

    user = authenticate(db, email, password)

    if user is None:
        login_failures.add(key)

        log_event(
            db, action="auth.login_failed",
            target=normalize_email(email),
            details={"ip": client_ip(request)},
        )

        raise HTTPException(
            status_code=401, detail="Incorrect email or password."
        )

    login_failures.clear(key)

    try:
        token, expires_in = create_access_token(user)
    except RuntimeError:
        logger.exception("JWT secret is not configured")

        raise HTTPException(
            status_code=500,
            detail="Server authentication is not configured."
        )

    log_event(db, action="auth.login", actor=user)

    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": expires_in,
        "user": public_user(user),
    }


@router.post("/login")
def login(
    body: LoginRequest,
    request: Request,
    db: Database = Depends(get_db),
):
    """Login with JSON. Used by the frontend."""

    return do_login(db, request, body.email, body.password)


@router.post("/token", include_in_schema=True)
def token(
    request: Request,
    form: OAuth2PasswordRequestForm = Depends(),
    db: Database = Depends(get_db),
):
    """Same login as a form (username = email). Used by Swagger Authorize."""

    return do_login(db, request, form.username, form.password)


@router.get("/me")
def me(user: dict = Depends(get_current_user)):
    return public_user(user)
