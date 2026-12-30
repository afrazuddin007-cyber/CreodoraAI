import io

import mongomock
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.api import issuer
from app.core.config import settings
from app.db.mongo import ensure_indexes, get_db
from app.main import app


KEY = {"X-Issuer-Key": "test-key"}


def make_png(color="white"):
    buffer = io.BytesIO()
    Image.new("RGB", (40, 40), color).save(buffer, "PNG")

    return buffer.getvalue()


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(settings, "ISSUER_API_KEY", "test-key")

    db = mongomock.MongoClient()["test"]
    ensure_indexes(db)
    app.dependency_overrides[get_db] = lambda: db

    yield TestClient(app)

    app.dependency_overrides.clear()


def register(client, png=None, headers=KEY, **overrides):
    data = {
        "issuer_name": "MVSR Engineering College",
        "holder_name": "Meera Iyer",
        "certificate_title": "Certificate of Participation",
        "event_name": "WEBXAI",
        "issue_date": "2026-12-01",
        **overrides,
    }

    return client.post(
        "/api/issuer/certificates",
        data=data,
        files={"file": ("c.png", png or make_png(), "image/png")},
        headers=headers,
    )


def test_register_returns_id_and_hash(client):
    response = register(client)

    assert response.status_code == 201

    body = response.json()

    assert body["public_id"].startswith("CS-")
    assert len(body["file_sha256"]) == 64
    assert body["status"] == "active"


def test_requires_issuer_key(client):
    assert register(client, headers={}).status_code == 401
    assert register(client, headers={"X-Issuer-Key": "wrong"}).status_code == 401


def test_rejects_same_file_twice(client):
    png = make_png()

    assert register(client, png=png).status_code == 201
    assert register(client, png=png).status_code == 409


def test_rejects_duplicate_certificate_number(client):
    assert register(
        client, png=make_png("red"), certificate_number="A-1"
    ).status_code == 201

    assert register(
        client, png=make_png("blue"), certificate_number="A-1"
    ).status_code == 409


def test_rejects_bad_file_and_bad_date(client):
    bad = client.post(
        "/api/issuer/certificates",
        data={"issuer_name": "X College", "holder_name": "Meera Iyer"},
        files={"file": ("c.txt", b"hello", "text/plain")},
        headers=KEY,
    )

    assert bad.status_code == 400
    assert register(client, issue_date="01-12-2026").status_code == 422


def test_public_lookup_hides_internal_fields(client):
    public_id = register(client).json()["public_id"]

    response = client.get(f"/api/verify/{public_id}")

    assert response.status_code == 200
    assert response.json()["holder_name"] == "Meera Iyer"
    assert "file_sha256" not in response.json()


def test_public_lookup_unknown_id(client):
    assert client.get("/api/verify/CS-AAAAA-BBBBB").status_code == 404
    assert client.get("/api/verify/not-an-id").status_code == 404
