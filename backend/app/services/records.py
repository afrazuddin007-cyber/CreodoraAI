import secrets
from datetime import datetime, timezone
from typing import Any

from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from app.services.hashing import normalize_text


# No 0/O/1/I so IDs survive being read aloud or printed.
ID_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


class DuplicateRecordError(Exception):
    """The certificate (or its file) is already registered."""


def new_public_id() -> str:
    body = "".join(secrets.choice(ID_ALPHABET) for _ in range(10))

    return f"CS-{body[:5]}-{body[5:]}"


def create_record(
    db: Database,
    *,
    issuer_name: str,
    holder_name: str,
    file_sha256: str,
    certificate_title: str | None = None,
    certificate_number: str | None = None,
    event_name: str | None = None,
    issue_date: str | None = None,
    registered_by: str | None = None,
) -> dict[str, Any]:

    if certificate_number and db.certificates.find_one({
        "issuer_name_normalized": normalize_text(issuer_name),
        "certificate_number": certificate_number,
    }):
        raise DuplicateRecordError(
            "This certificate number is already registered "
            "for this issuer."
        )

    document = {
        "public_id": new_public_id(),
        "issuer_name": issuer_name.strip(),
        "issuer_name_normalized": normalize_text(issuer_name),
        "holder_name": holder_name.strip(),
        "holder_name_normalized": normalize_text(holder_name),
        "certificate_title": certificate_title,
        "certificate_number": certificate_number,
        "event_name": event_name,
        "issue_date": issue_date,
        "file_sha256": file_sha256,
        "status": "active",
        "registered_by": registered_by,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    try:
        db.certificates.insert_one(document)
    except DuplicateKeyError as error:
        raise DuplicateRecordError(
            "This exact file is already registered."
        ) from error

    document.pop("_id", None)

    return document


def get_by_public_id(
    db: Database,
    public_id: str
) -> dict[str, Any] | None:

    return db.certificates.find_one(
        {"public_id": public_id.strip().upper()},
        {"_id": 0},
    )
