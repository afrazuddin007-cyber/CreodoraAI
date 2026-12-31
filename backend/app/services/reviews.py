import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from pymongo import ReturnDocument
from pymongo.database import Database

from app.core.config import settings

FINAL_STATUS = {"approved": "record_matched", "rejected": "mismatch"}
SUMMARY_FIELDS = {
    "_id": 0, "review_id": 1, "verification_id": 1, "state": 1,
    "reasons": 1, "matched_record": 1, "created_at": 1,
    "decided_at": 1, "decided_by_email": 1, "note": 1,
}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_review(
    db: Database,
    *,
    verification_id: str,
    file_sha256: str,
    reasons: list[str],
    comparisons: list[dict],
    extracted: dict,
    matched_record: dict | None,
    content: bytes,
    content_type: str,
) -> str:
    """Queue a verification for human review and keep the file until
    a decision is made. Returns the review id."""

    existing = db.reviews.find_one(
        {"file_sha256": file_sha256, "state": "pending"},
        {"review_id": 1, "_id": 0},
    )

    if existing:
        return existing["review_id"]

    review_id = uuid.uuid4().hex[:12]

    db.review_files.insert_one({
        "review_id": review_id,
        "content_type": content_type,
        "data": content,
        "expires_at": datetime.now(timezone.utc) + timedelta(
            days=settings.REVIEW_FILE_RETENTION_DAYS
        ),
    })

    db.reviews.insert_one({
        "review_id": review_id,
        "verification_id": verification_id,
        "state": "pending",
        "file_sha256": file_sha256,
        "reasons": reasons,
        "comparisons": comparisons,
        "extracted": extracted,
        "matched_record": matched_record,
        "created_at": now_iso(),
    })

    return review_id


def decide_review(
    db: Database,
    review_id: str,
    *,
    decision: str,
    note: str | None,
    reviewer: dict[str, Any],
) -> dict[str, Any] | None:
    """Record a decision once. Returns None if it was already decided
    (or does not exist)."""

    state = "approved" if decision == "approve" else "rejected"
    decided_at = now_iso()

    updated = db.reviews.find_one_and_update(
        {"review_id": review_id, "state": "pending"},
        {"$set": {
            "state": state,
            "note": note,
            "decided_at": decided_at,
            "decided_by": reviewer["user_id"],
            "decided_by_email": reviewer["email"],
        }},
        return_document=ReturnDocument.AFTER,
    )

    if updated is None:
        return None

    updated.pop("_id", None)

    db.review_files.delete_one({"review_id": review_id})

    db.verifications.update_one(
        {"verification_id": updated["verification_id"]},
        {"$set": {
            "review_state": state,
            "final_status": FINAL_STATUS[state],
            "decided_at": decided_at,
        }},
    )

    return updated
