import hmac
import logging
import re
from datetime import datetime

from fastapi import (
    APIRouter, Depends, File, Form, Header, HTTPException, UploadFile,
)
from fastapi.concurrency import run_in_threadpool
from pymongo.database import Database

from app.api.certificates import MAX_FILE_SIZE, validate_file
from app.core.config import settings
from app.db.mongo import get_db
from app.schemas.certificate import (
    CertificateRecordOut, PublicCertificateOut,
)
from app.services.hashing import sha256_hex
from app.services.records import (
    DuplicateRecordError, create_record, get_by_public_id,
)


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Issuer records"])

PUBLIC_ID_PATTERN = re.compile(r"CS-[A-Z0-9]{5}-[A-Z0-9]{5}")


def require_issuer(x_issuer_key: str | None = Header(default=None)):
    """Temporary issuer check. Replaced by JWT roles in phase 3."""

    expected = settings.ISSUER_API_KEY

    if not expected or not x_issuer_key or not hmac.compare_digest(
        x_issuer_key, expected
    ):
        raise HTTPException(
            status_code=401,
            detail="A valid issuer key is required."
        )


def clean(value: str | None) -> str | None:
    value = (value or "").strip()

    return value or None


@router.post(
    "/issuer/certificates",
    response_model=CertificateRecordOut,
    status_code=201,
    dependencies=[Depends(require_issuer)],
)
async def register_certificate(
    file: UploadFile = File(...),
    issuer_name: str = Form(..., min_length=2, max_length=200),
    holder_name: str = Form(..., min_length=2, max_length=200),
    certificate_title: str | None = Form(None, max_length=200),
    certificate_number: str | None = Form(None, max_length=100),
    event_name: str | None = Form(None, max_length=200),
    issue_date: str | None = Form(None),
    db: Database = Depends(get_db),
):
    """Register a genuine certificate and store its SHA-256 hash."""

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
        )

    except DuplicateRecordError as error:
        raise HTTPException(status_code=409, detail=str(error))

    except Exception:
        logger.exception("Registering certificate failed")

        raise HTTPException(
            status_code=500,
            detail="Could not save the certificate record."
        )

    return record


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
