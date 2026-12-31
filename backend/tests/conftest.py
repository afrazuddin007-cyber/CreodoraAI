import mongomock
import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.ratelimit import login_failures, verify_hits
from app.core.security import create_access_token
from app.db.mongo import ensure_indexes, get_db
from app.main import app
from app.services.users import create_user


@pytest.fixture(autouse=True)
def clean_state(monkeypatch):
    monkeypatch.setattr(settings, "JWT_SECRET", "t" * 48)
    login_failures.clear()
    verify_hits.clear()

    yield

    app.dependency_overrides.clear()


@pytest.fixture
def db():
    database = mongomock.MongoClient()["test"]
    ensure_indexes(database)
    app.dependency_overrides[get_db] = lambda: database

    return database


@pytest.fixture
def api(db):
    return TestClient(app)


@pytest.fixture
def make_headers(db):
    """Create a user and return Authorization headers for them."""

    def factory(role="issuer", email=None, issuer_name="MVSR Engineering College"):
        user = create_user(
            db,
            email=email or f"{role}-{issuer_name}@example.com".replace(" ", ""),
            password="correct-horse-battery",
            role=role,
            issuer_name=issuer_name if role == "issuer" else None,
        )
        token, _ = create_access_token(user)

        return {"Authorization": f"Bearer {token}"}

    return factory
