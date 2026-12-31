import re
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field
from pymongo.database import Database

from app.api.deps import require_roles
from app.db.mongo import get_db
from app.services.audit import log_event
from app.services.reviews import SUMMARY_FIELDS, decide_review


router = APIRouter(prefix="/api", tags=["Review and audit"])

reviewer_or_admin = require_roles("reviewer", "admin")
admin_only = require_roles("admin")

REVIEW_ID = re.compile(r"[0-9a-f]{12}")


class Decision(BaseModel):
    decision: Literal["approve", "reject"]
    note: str | None = Field(default=None, max_length=500)


def not_found() -> HTTPException:
    return HTTPException(status_code=404, detail="Review not found.")


@router.get("/reviews")
def list_reviews(
    state: Literal["pending", "approved", "rejected", "all"] = "pending",
    limit: int = Query(50, ge=1, le=100),
    skip: int = Query(0, ge=0),
    user: dict = Depends(reviewer_or_admin),
    db: Database = Depends(get_db),
):
    """The review queue, oldest pending first."""

    query = {} if state == "all" else {"state": state}
    direction = 1 if state == "pending" else -1

    items = list(
        db.reviews.find(query, SUMMARY_FIELDS)
        .sort("created_at", direction)
        .skip(skip)
        .limit(limit)
    )

    return {
        "total": db.reviews.count_documents(query),
        "items": items,
    }


@router.get("/reviews/{review_id}")
def review_detail(
    review_id: str,
    user: dict = Depends(reviewer_or_admin),
    db: Database = Depends(get_db),
):
    review = REVIEW_ID.fullmatch(review_id) and db.reviews.find_one(
        {"review_id": review_id}, {"_id": 0}
    )

    if not review:
        raise not_found()

    review["file_available"] = bool(
        db.review_files.count_documents({"review_id": review_id})
    )

    return review


@router.get("/reviews/{review_id}/file")
def review_file(
    review_id: str,
    user: dict = Depends(reviewer_or_admin),
    db: Database = Depends(get_db),
):
    """The uploaded certificate, kept only while the review is pending."""

    stored = REVIEW_ID.fullmatch(review_id) and db.review_files.find_one(
        {"review_id": review_id}
    )

    if not stored:
        raise HTTPException(
            status_code=404,
            detail="The file is no longer available."
        )

    return Response(
        content=bytes(stored["data"]),
        media_type=stored["content_type"],
        headers={
            "Content-Disposition": 'inline; filename="certificate"',
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post("/reviews/{review_id}/decision")
def decide(
    review_id: str,
    body: Decision,
    user: dict = Depends(reviewer_or_admin),
    db: Database = Depends(get_db),
):
    note = (body.note or "").strip() or None

    if body.decision == "reject" and not note:
        raise HTTPException(
            status_code=422, detail="A note is required to reject."
        )

    if not REVIEW_ID.fullmatch(review_id):
        raise not_found()

    updated = decide_review(
        db, review_id, decision=body.decision, note=note, reviewer=user
    )

    if updated is None:
        if db.reviews.count_documents({"review_id": review_id}):
            raise HTTPException(
                status_code=409, detail="This review was already decided."
            )

        raise not_found()

    log_event(
        db, action="review.decide", actor=user, target=review_id,
        details={"decision": body.decision},
    )

    return updated


@router.get("/audit")
def audit_log(
    action: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    skip: int = Query(0, ge=0),
    user: dict = Depends(admin_only),
    db: Database = Depends(get_db),
):
    query = {"action": action} if action else {}

    items = list(
        db.audit_log.find(query, {"_id": 0})
        .sort("created_at", -1)
        .skip(skip)
        .limit(limit)
    )

    return {"total": db.audit_log.count_documents(query), "items": items}


@router.get("/stats")
def stats(
    user: dict = Depends(reviewer_or_admin),
    db: Database = Depends(get_db),
):
    """Counts for dashboard cards."""

    statuses = [
        "verified", "record_matched", "mismatch",
        "needs_review", "unverifiable", "revoked",
    ]

    return {
        "certificates": db.certificates.count_documents({}),
        "revoked_certificates": db.certificates.count_documents(
            {"status": "revoked"}
        ),
        "verifications": db.verifications.count_documents({}),
        "verifications_by_status": {
            status: db.verifications.count_documents({"status": status})
            for status in statuses
        },
        "pending_reviews": db.reviews.count_documents({"state": "pending"}),
    }
