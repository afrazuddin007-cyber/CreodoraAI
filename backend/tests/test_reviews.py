import io

import pytest
from PIL import Image

from app.api import verify as verify_api


def png(color="white"):
    buffer = io.BytesIO()
    Image.new("RGB", (40, 40), color).save(buffer, "PNG")

    return buffer.getvalue()


def field(value):
    return {"status": "extracted", "value": value}


@pytest.fixture
def uncertain_upload(api, db, monkeypatch):
    """A registered certificate, and an upload that needs human review
    (right issuer and event, different name, no certificate number)."""

    db.certificates.insert_one({
        "public_id": "CS-AAAAA-BBBBB",
        "issuer_name": "MVSR Engineering College",
        "holder_name": "Meera Iyer",
        "certificate_title": None, "certificate_number": None,
        "event_name": "WEBXAI", "issue_date": None,
        "file_sha256": "f" * 64, "status": "active",
    })

    monkeypatch.setattr(
        verify_api, "process_certificate",
        lambda content, ctype: {"extracted_fields": {
            "raw_text": "MVSR ENGINEERING COLLEGE Rohan Das WEBXAI",
            "fields_detailed": {"fields": {
                "student_name": field("Rohan Das"),
                "issuing_institution": field("MVSR ENGINEERING COLLEGE"),
                "event_name": field("WEBXAI"),
            }},
            "review_required": [],
        }},
    )

    content = png("blue")

    def upload(data=content):
        return api.post(
            "/api/verify", files={"file": ("c.png", data, "image/png")}
        )

    return upload, content


def pending(api, headers):
    return api.get("/api/reviews", headers=headers).json()


def test_uncertain_upload_is_queued(api, make_headers, uncertain_upload):
    upload, _ = uncertain_upload

    body = upload().json()

    assert body["status"] == "needs_review"
    assert body["review_state"] == "pending"

    queue = pending(api, make_headers("reviewer", issuer_name=None))

    assert queue["total"] == 1
    assert queue["items"][0]["verification_id"] == body["verification_id"]
    assert queue["items"][0]["matched_record"]["public_id"] == "CS-AAAAA-BBBBB"


def test_same_file_twice_makes_one_review(api, make_headers, uncertain_upload):
    upload, _ = uncertain_upload

    upload()
    upload()

    assert pending(api, make_headers("admin", issuer_name=None))["total"] == 1


def test_confident_results_are_not_queued(api, db, make_headers, monkeypatch):
    monkeypatch.setattr(
        verify_api, "process_certificate",
        lambda content, ctype: {"extracted_fields": {
            "raw_text": "nothing relevant", "fields_detailed": {"fields": {}},
            "review_required": [],
        }},
    )

    body = api.post(
        "/api/verify", files={"file": ("c.png", png(), "image/png")}
    ).json()

    assert body["status"] == "unverifiable"
    assert body["review_state"] is None
    assert pending(api, make_headers("reviewer", issuer_name=None))["total"] == 0


def test_only_reviewers_and_admins_can_see_the_queue(api, make_headers):
    assert api.get("/api/reviews").status_code == 401
    assert api.get(
        "/api/reviews", headers=make_headers("issuer")
    ).status_code == 403
    assert api.get(
        "/api/reviews", headers=make_headers("reviewer", issuer_name=None)
    ).status_code == 200


def test_reviewer_can_see_detail_and_file(api, make_headers, uncertain_upload):
    upload, content = uncertain_upload
    upload()

    headers = make_headers("reviewer", issuer_name=None)
    review_id = pending(api, headers)["items"][0]["review_id"]

    detail = api.get(f"/api/reviews/{review_id}", headers=headers).json()

    assert detail["file_available"] is True
    assert any(c["field"] == "holder_name" for c in detail["comparisons"])

    file_response = api.get(f"/api/reviews/{review_id}/file", headers=headers)

    assert file_response.status_code == 200
    assert file_response.content == content
    assert file_response.headers["content-type"] == "image/png"
    assert file_response.headers["cache-control"] == "no-store"
    assert api.get(f"/api/reviews/{review_id}/file").status_code == 401


def test_approve_updates_result_and_deletes_the_file(
    api, db, make_headers, uncertain_upload
):
    upload, _ = uncertain_upload
    verification_id = upload().json()["verification_id"]

    headers = make_headers("reviewer", issuer_name=None)
    review_id = pending(api, headers)["items"][0]["review_id"]

    response = api.post(
        f"/api/reviews/{review_id}/decision",
        json={"decision": "approve", "note": "Checked with issuer"},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["state"] == "approved"

    public = api.get(f"/api/verify/result/{verification_id}").json()

    assert public["final_status"] == "record_matched"
    assert public["review_state"] == "approved"
    assert "reasons" not in public and "comparisons" not in public

    assert db.review_files.count_documents({}) == 0
    assert api.get(
        f"/api/reviews/{review_id}/file", headers=headers
    ).status_code == 404


def test_reject_needs_a_note_and_sets_mismatch(
    api, make_headers, uncertain_upload
):
    upload, _ = uncertain_upload
    verification_id = upload().json()["verification_id"]

    headers = make_headers("reviewer", issuer_name=None)
    review_id = pending(api, headers)["items"][0]["review_id"]
    url = f"/api/reviews/{review_id}/decision"

    assert api.post(
        url, json={"decision": "reject"}, headers=headers
    ).status_code == 422

    assert api.post(
        url, json={"decision": "reject", "note": "Name edited"},
        headers=headers,
    ).status_code == 200

    result = api.get(f"/api/verify/result/{verification_id}").json()

    assert result["final_status"] == "mismatch"


def test_decision_cannot_be_changed_twice(api, make_headers, uncertain_upload):
    upload, _ = uncertain_upload
    upload()

    headers = make_headers("reviewer", issuer_name=None)
    review_id = pending(api, headers)["items"][0]["review_id"]
    url = f"/api/reviews/{review_id}/decision"

    assert api.post(url, json={"decision": "approve"}, headers=headers).status_code == 200
    assert api.post(url, json={"decision": "reject", "note": "x"}, headers=headers).status_code == 409
    assert api.post(
        "/api/reviews/aaaaaaaaaaaa/decision",
        json={"decision": "approve"}, headers=headers,
    ).status_code == 404


def test_pending_result_has_no_final_status_yet(api, uncertain_upload):
    upload, _ = uncertain_upload
    verification_id = upload().json()["verification_id"]

    result = api.get(f"/api/verify/result/{verification_id}").json()

    assert result["status"] == "needs_review"
    assert result["review_state"] == "pending"
    assert result["final_status"] is None

    assert api.get("/api/verify/result/not-an-id").status_code == 404
    assert api.get("/api/verify/result/" + "a" * 16).status_code == 404


def test_audit_log_is_admin_only_and_records_decisions(
    api, make_headers, uncertain_upload
):
    upload, _ = uncertain_upload
    upload()

    reviewer = make_headers("reviewer", issuer_name=None)
    admin = make_headers("admin", issuer_name=None)
    review_id = pending(api, reviewer)["items"][0]["review_id"]

    api.post(
        f"/api/reviews/{review_id}/decision",
        json={"decision": "approve"}, headers=reviewer,
    )

    assert api.get("/api/audit", headers=reviewer).status_code == 403
    assert api.get("/api/audit").status_code == 401

    audit = api.get("/api/audit?action=review.decide", headers=admin).json()

    assert audit["total"] == 1
    assert audit["items"][0]["actor"]["role"] == "reviewer"
    assert audit["items"][0]["target"] == review_id


def test_stats_for_dashboard(api, make_headers, uncertain_upload):
    upload, _ = uncertain_upload
    upload()

    stats = api.get(
        "/api/stats", headers=make_headers("admin", issuer_name=None)
    ).json()

    assert stats["certificates"] == 1
    assert stats["pending_reviews"] == 1
    assert stats["verifications_by_status"]["needs_review"] == 1
    assert api.get(
        "/api/stats", headers=make_headers("issuer")
    ).status_code == 403
