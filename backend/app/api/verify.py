import logging
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from pymongo.database import Database

from app.api.certificates import MAX_FILE_SIZE, validate_file
from app.db.mongo import get_db
from app.services.hashing import sha256_hex
from app.services.pipeline import process_certificate
from app.services.verification import verify_against_records


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Verification"])

MAX_RECORDS_SCANNED = 5000


def field_value(extracted: dict, name: str):
    field = (
        extracted.get("fields_detailed", {})
        .get("fields", {})
        .get(name)
    )

    if field and field.get("status") == "extracted":
        return field.get("value")

    return None


def summarize_extraction(extracted: dict) -> dict:
    return {
        "holder_name": (
            field_value(extracted, "student_name")
            or field_value(extracted, "team_name")
        ),
        "issuer_name": field_value(extracted, "issuing_institution"),
        "certificate_number": field_value(extracted, "certificate_number"),
        "event_name": field_value(extracted, "event_name"),
        "certificate_title": (
            field_value(extracted, "certificate_title")
            or field_value(extracted, "training_title")
            or field_value(extracted, "qualification_or_course")
        ),
        "issue_date": field_value(extracted, "issue_date"),
    }


def public_view(record: dict | None) -> dict | None:
    if not record:
        return None

    return {
        key: record.get(key)
        for key in (
            "public_id", "issuer_name", "holder_name",
            "certificate_title", "event_name", "issue_date", "status",
        )
    }


def run_verification(db: Database, content: bytes, content_type: str):
    file_hash = sha256_hex(content)

    exact = db.certificates.find_one({"file_sha256": file_hash}, {"_id": 0})

    if exact:
        revoked = exact["status"] == "revoked"

        return {
            "status": "revoked" if revoked else "verified",
            "hash_match": True,
            "record": exact,
            "comparisons": [],
            "reasons": [
                "The issuer has revoked this certificate."
                if revoked else
                "This file is byte-for-byte identical to the file the "
                "issuer registered."
            ],
            "extracted": {},
            "review_required": [],
            "file_sha256": file_hash,
        }

    pipeline_result = process_certificate(content, content_type)
    extracted_fields = pipeline_result["extracted_fields"]

    records = list(
        db.certificates.find({}, {"_id": 0}).limit(MAX_RECORDS_SCANNED)
    )

    outcome = verify_against_records(
        records,
        extracted_fields.get("raw_text", ""),
        summarize_extraction(extracted_fields),
    )

    return {
        "status": outcome["status"],
        "hash_match": False,
        "record": outcome["record"],
        "comparisons": outcome["comparisons"],
        "reasons": outcome["reasons"],
        "extracted": summarize_extraction(extracted_fields),
        "review_required": extracted_fields.get("review_required", []),
        "file_sha256": file_hash,
    }


@router.post("/verify")
async def verify_certificate(
    file: UploadFile = File(...),
    db: Database = Depends(get_db),
):
    """Check an uploaded certificate against issuer-registered records."""

    content = await file.read(MAX_FILE_SIZE + 1)

    validate_file(content, file.content_type)

    try:
        outcome = await run_in_threadpool(
            run_verification, db, content, file.content_type
        )

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    except Exception:
        logger.exception("Certificate verification failed")

        raise HTTPException(
            status_code=500,
            detail="An error occurred while verifying the certificate."
        )

    verification_id = uuid.uuid4().hex[:12]

    response = {
        "verification_id": verification_id,
        "status": outcome["status"],
        "hash_match": outcome["hash_match"],
        "reasons": outcome["reasons"],
        "matched_record": public_view(outcome["record"]),
        "comparisons": outcome["comparisons"],
        "extracted": outcome["extracted"],
        "review_required": outcome["review_required"],
        "file_sha256": outcome["file_sha256"],
    }

    try:
        await run_in_threadpool(
            db.verifications.insert_one,
            {
                **response,
                "matched_public_id": (
                    outcome["record"]["public_id"]
                    if outcome["record"] else None
                ),
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
        )
    except Exception:
        logger.exception("Could not save verification history")

    return response
