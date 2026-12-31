import re
import uuid
from datetime import datetime, timezone
from typing import Any

from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app.core.security import (
    DUMMY_HASH, hash_password, verify_password,
)

ROLES = ("admin", "issuer", "reviewer")
EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


class DuplicateUserError(Exception):
    pass


def normalize_email(email: str) -> str:
    return email.strip().casefold()


def valid_email(email: str) -> bool:
    return bool(EMAIL_PATTERN.fullmatch(normalize_email(email)))


def create_user(
    db: Database,
    *,
    email: str,
    password: str,
    role: str,
    issuer_name: str | None = None,
) -> dict[str, Any]:

    if role not in ROLES:
        raise ValueError("Unknown role.")

    if role == "issuer" and not (issuer_name or "").strip():
        raise ValueError("issuer_name is required for issuer accounts.")

    document = {
        "user_id": uuid.uuid4().hex,
        "email": normalize_email(email),
        "password_hash": hash_password(password),
        "role": role,
        "issuer_name": (issuer_name or "").strip() or None,
        "active": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    try:
        db.users.insert_one(document)
    except DuplicateKeyError as error:
        raise DuplicateUserError(
            "An account with this email already exists."
        ) from error

    document.pop("_id", None)
    document.pop("password_hash", None)

    return document


def authenticate(
    db: Database, email: str, password: str
) -> dict[str, Any] | None:
    """Return the user for valid credentials, otherwise None."""

    user = db.users.find_one({"email": normalize_email(email)})

    if user is None:
        verify_password(password, DUMMY_HASH)

        return None

    if not verify_password(password, user["password_hash"]):
        return None

    if not user.get("active"):
        return None

    user.pop("_id", None)
    user.pop("password_hash", None)

    return user
