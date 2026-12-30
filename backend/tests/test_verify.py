import io

import mongomock
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.api import verify as verify_api
from app.db.mongo import ensure_indexes, get_db
from app.main import app
from app.services.verification import verify_against_records


def record(**overrides):
    base = {
        "public_id": "CS-AAAAA-BBBBB",
        "issuer_name": "MVSR Engineering College",
        "holder_name": "Meera Iyer",
        "certificate_title": "Certificate of Participation",
        "certificate_number": None,
        "event_name": "WEBXAI",
        "issue_date": None,
        "status": "active",
    }
    base.update(overrides)

    return base


TEXT = (
    "MVSR ENGINEERING COLLEGE CERTIFICATE OF PARTICIPATION "
    "PRESENTED TO Meera Iyer For participating in WEBXAI"
)

EXTRACTED = {
    "holder_name": "Meera Iyer",
    "issuer_name": "MVSR ENGINEERING COLLEGE",
    "event_name": "WEBXAI",
}


def run(records, text=TEXT, extracted=EXTRACTED):
    return verify_against_records(records, text, extracted)


def test_unregistered_is_unverifiable():
    assert run([])["status"] == "unverifiable"
    assert run([record(issuer_name="Other University")])["status"] == "unverifiable"


def test_full_match_without_id_is_record_matched():
    assert run([record()])["status"] == "record_matched"


def test_ocr_lookalike_goes_to_review():
    text = TEXT.replace("Meera Iyer", "Meera lyer")
    extracted = {**EXTRACTED, "holder_name": "Meera lyer"}

    assert run([record()], text, extracted)["status"] == "needs_review"


def test_edited_name_without_id_goes_to_review_not_mismatch():
    text = TEXT.replace("Meera Iyer", "Rohan Das")
    extracted = {**EXTRACTED, "holder_name": "Rohan Das"}

    outcome = run([record()], text, extracted)

    assert outcome["status"] == "needs_review"


def test_edited_name_with_certificate_number_is_mismatch():
    rec = record(certificate_number="MV-2026-0042")
    text = TEXT.replace("Meera Iyer", "Rohan Das") + " Certificate No MV-2026-0042"
    extracted = {
        **EXTRACTED, "holder_name": "Rohan Das",
        "certificate_number": "MV-2026-0042",
    }

    outcome = run([rec], text, extracted)

    assert outcome["status"] == "mismatch"
    assert any("Rohan Das" in reason for reason in outcome["reasons"])


def test_single_letter_edit_is_mismatch_with_id():
    rec = record(certificate_number="MV-2026-0042")
    text = TEXT.replace("Iyer", "Iyar") + " MV-2026-0042"
    extracted = {
        **EXTRACTED, "holder_name": "Meera Iyar",
        "certificate_number": "MV-2026-0042",
    }

    assert run([rec], text, extracted)["status"] == "mismatch"


def test_public_id_printed_on_certificate_is_a_strong_anchor():
    text = TEXT.replace("Meera Iyer", "Rohan Das") + " ID CS-AAAAA-BBBBB"
    extracted = {**EXTRACTED, "holder_name": "Rohan Das"}

    assert run([record()], text, extracted)["status"] == "mismatch"


def test_revoked_record():
    assert run([record(status="revoked")])["status"] == "revoked"


@pytest.fixture
def client(monkeypatch):
    db = mongomock.MongoClient()["test"]
    ensure_indexes(db)
    app.dependency_overrides[get_db] = lambda: db

    yield TestClient(app), db

    app.dependency_overrides.clear()


def png(color):
    buffer = io.BytesIO()
    Image.new("RGB", (40, 40), color).save(buffer, "PNG")

    return buffer.getvalue()


def test_identical_file_is_verified_without_ocr(client, monkeypatch):
    test_client, db = client

    def boom(*args):
        raise AssertionError("OCR must not run for an exact hash match")

    monkeypatch.setattr(verify_api, "process_certificate", boom)

    from app.services.hashing import sha256_hex

    content = png("red")
    db.certificates.insert_one({
        **record(), "file_sha256": sha256_hex(content),
    })

    response = test_client.post(
        "/api/verify", files={"file": ("c.png", content, "image/png")}
    )

    body = response.json()

    assert response.status_code == 200
    assert body["status"] == "verified"
    assert body["hash_match"] is True
    assert db.verifications.count_documents({}) == 1


def test_changed_file_uses_field_matching(client, monkeypatch):
    test_client, db = client

    monkeypatch.setattr(
        verify_api, "process_certificate",
        lambda content, ctype: {"extracted_fields": {
            "raw_text": TEXT, "fields_detailed": {"fields": {}},
            "review_required": [],
        }},
    )

    db.certificates.insert_one({**record(), "file_sha256": "x" * 64})

    response = test_client.post(
        "/api/verify", files={"file": ("c.png", png("blue"), "image/png")}
    )

    body = response.json()

    assert body["status"] == "record_matched"
    assert body["hash_match"] is False
    assert "file_sha256" not in body["matched_record"]


def test_rejects_non_certificate_files(client):
    test_client, _ = client

    response = test_client.post(
        "/api/verify", files={"file": ("a.txt", b"hi", "text/plain")}
    )

    assert response.status_code == 400


def test_q_read_as_g_is_close_not_mismatch():
    text = TEXT.replace("Meera Iyer", "Laqshya Basvoju").replace("Laqshya", "Lagshya")
    extracted = {**EXTRACTED, "holder_name": "Lagshya Basvoju"}

    outcome = run([record(holder_name="Laqshya Basvoju")], text, extracted)

    holder = next(c for c in outcome["comparisons"] if c["field"] == "holder_name")

    assert holder["result"] == "close"
    assert outcome["status"] == "needs_review"
