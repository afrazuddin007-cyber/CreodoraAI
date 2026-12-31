from fastapi.testclient import TestClient
from pymongo.errors import ServerSelectionTimeoutError

from app.db.mongo import get_db
from app.main import app


class BrokenCollection:
    def find_one(self, *args, **kwargs):
        raise ServerSelectionTimeoutError("connection refused")


class BrokenDatabase:
    users = BrokenCollection()
    audit_log = BrokenCollection()


def test_stopped_database_returns_503_not_500():
    app.dependency_overrides[get_db] = lambda: BrokenDatabase()

    response = TestClient(app).post(
        "/api/auth/login",
        json={"email": "a@b.edu", "password": "whatever-123"},
    )

    assert response.status_code == 503
    assert "database" in response.json()["detail"].lower()
