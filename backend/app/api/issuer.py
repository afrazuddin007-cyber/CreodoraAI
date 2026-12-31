import logging
import re
from datetime import datetime, timezone

from fastapi import (
    APIRouter, Depends, File, Form, HTTPException, Query, UploadFile,
)
from fastapi.concurrency import run_in_threadpool
from pymongo.database import Database

from app.api.certificates import MAX_FILE_SIZE, validate_file
from app.api.deps import require_roles
from app.db.mongo import get_db
from app.schemas.certificate import (
    CertificateRecordOut, PublicCertificateOut,
)
from app.services.audit import log_event
from app.services.hashing import normalize_text, sha256_hex
from app.services.records import (
    DuplicateRecordError, create_record, get_by_public_id,
)


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Issuer records"])

PUBLIC_ID_PATTERN = re.compile(r"CS-[A-Z0-9]{5}-[A-Z0-9]{5}")

issuer_or_admin = require_roles("issuer", "admin")


def clean(value: str | None) -> str | None:
    value = (value or "").strip()

    return value or None


def can_manage(user: dict, record: dict) -> bool:
    if user["role"] == "admin":
        return True

    return (
        record.get("issuer_name_normalized")
        == normalize_text(user.get("issuer_name"))
    )


@router.post(
    "/issuer/certificates",
    response_model=CertificateRecordOut,
    status_code=201,
)
async def register_certificate(
    file: UploadFile = File(...),
    issuer_name: str | None = Form(None, max_length=200),
    holder_name: str = Form(..., min_length=2, max_length=200),
    certificate_title: str | None = Form(None, max_length=200),
    certificate_number: str | None = Form(None, max_length=100),
    event_name: str | None = Form(None, max_length=200),
    issue_date: str | None = Form(None),
    user: dict = Depends(issuer_or_admin),
    db: Database = Depends(get_db),
):
    """Register a genuine certificate and store its SHA-256 hash.

    Issuers always register under their own organisation name.
    Admins must say which issuer the certificate belongs to.
    """

    issuer_name = clean(issuer_name)

    if user["role"] == "issuer":
        if issuer_name and normalize_text(issuer_name) != normalize_text(
            user["issuer_name"]
        ):
            raise HTTPException(
                status_code=403,
                detail="You can only register certificates for your "
                       "own organisation."
            )

        issuer_name = user["issuer_name"]

    elif not issuer_name:
        raise HTTPException(
            status_code=422, detail="issuer_name is required for admins."
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    validate_file(content, file.content_type)

    issue_date = clean(issue_date)

    if issue_date:
        try:
            datetime.strptime(issue_date, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(
                status_code=422,
                detail="issue_date must be in YYYY-MM-DD format."
            )

    try:
        record = await run_in_threadpool(
            create_record,
            db,
            issuer_name=issuer_name,
            holder_name=holder_name,
            file_sha256=sha256_hex(content),
            certificate_title=clean(certificate_title),
            certificate_number=clean(certificate_number),
            event_name=clean(event_name),
            issue_date=issue_date,
            registered_by=user["user_id"],
        )

    except DuplicateRecordError as error:
        raise HTTPException(status_code=409, detail=str(error))

    except Exception:
        logger.exception("Registering certificate failed")

        raise HTTPException(
            status_code=500,
            detail="Could not save the certificate record."
        )

    log_event(
        db, action="certificate.register", actor=user,
        target=record["public_id"],
    )

    return record


@router.get(
    "/issuer/certificates",
    response_model=list[CertificateRecordOut],
)
def list_certificates(
    limit: int = Query(50, ge=1, le=100),
    skip: int = Query(0, ge=0),
    user: dict = Depends(issuer_or_admin),
    db: Database = Depends(get_db),
):
    """Issuers see their own organisation's certificates. Admins see all."""

    query = {}

    if user["role"] == "issuer":
        query["issuer_name_normalized"] = normalize_text(user["issuer_name"])

    cursor = (
        db.certificates.find(query, {"_id": 0})
        .sort("created_at", -1)
        .skip(skip)
        .limit(limit)
    )

    return list(cursor)


@router.post(
    "/issuer/certificates/{public_id}/revoke",
    response_model=CertificateRecordOut,
)
def revoke_certificate(
    public_id: str,
    user: dict = Depends(issuer_or_admin),
    db: Database = Depends(get_db),
):
    record = get_by_public_id(db, public_id)

    # 404 for other organisations' records, so IDs can't be probed.
    if record is None or not can_manage(user, record):
        raise HTTPException(status_code=404, detail="Certificate not found.")

    if record["status"] != "revoked":
        db.certificates.update_one(
            {"public_id": record["public_id"]},
            {"$set": {
                "status": "revoked",
                "revoked_at": datetime.now(timezone.utc).isoformat(),
                "revoked_by": user["user_id"],
            }},
        )

        log_event(
            db, action="certificate.revoke", actor=user,
            target=record["public_id"],
        )

    return get_by_public_id(db, public_id)


@router.get(
    "/verify/{public_id}",
    response_model=PublicCertificateOut,
)
async def public_lookup(
    public_id: str,
    db: Database = Depends(get_db),
):
    """Public lookup by QR / certificate ID."""

    if not PUBLIC_ID_PATTERN.fullmatch(public_id.strip().upper()):
        raise HTTPException(
            status_code=404,
            detail="No certificate found for this ID."
        )

    record = await run_in_threadpool(get_by_public_id, db, public_id)

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="No certificate found for this ID."
        )

    return record
