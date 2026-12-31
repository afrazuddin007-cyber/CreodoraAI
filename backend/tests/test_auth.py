import time

import jwt

from app.core.config import settings
from app.core.ratelimit import verify_hits
from app.services.users import create_user


PASSWORD = "correct-horse-battery"


def make_admin(db, email="admin@example.com"):
    return create_user(db, email=email, password=PASSWORD, role="admin")


def login(api, email="admin@example.com", password=PASSWORD):
    return api.post(
        "/api/auth/login", json={"email": email, "password": password}
    )


def bearer(response):
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_login_returns_token_and_user(api, db):
    make_admin(db)

    response = login(api)

    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["user"]["role"] == "admin"
    assert "password" not in str(response.json()).lower().replace("password_hash", "")

    me = api.get("/api/auth/me", headers=bearer(response))

    assert me.json()["email"] == "admin@example.com"


def test_email_is_case_insensitive(api, db):
    make_admin(db)

    assert login(api, email="  ADMIN@Example.com ").status_code == 200


def test_swagger_form_login_works(api, db):
    make_admin(db)

    response = api.post(
        "/api/auth/token",
        data={"username": "admin@example.com", "password": PASSWORD},
    )

    assert response.status_code == 200


def test_wrong_password_and_unknown_user_look_identical(api, db):
    make_admin(db)

    wrong = login(api, password="wrong-password-123")
    unknown = login(api, email="nobody@example.com")

    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_repeated_failures_lock_the_account(api, db):
    make_admin(db)

    for _ in range(settings.LOGIN_MAX_FAILURES):
        assert login(api, password="wrong-password-123").status_code == 401

    # Even the right password is refused while locked.
    assert login(api).status_code == 429


def test_me_requires_a_valid_token(api, db):
    make_admin(db)

    assert api.get("/api/auth/me").status_code == 401
    assert api.get(
        "/api/auth/me", headers={"Authorization": "Bearer nope"}
    ).status_code == 401


def test_expired_and_forged_tokens_are_rejected(api, db):
    user = make_admin(db)
    now = int(time.time())

    expired = jwt.encode(
        {"sub": user["user_id"], "role": "admin", "exp": now - 10},
        settings.JWT_SECRET, algorithm="HS256",
    )
    forged = jwt.encode(
        {"sub": user["user_id"], "role": "admin", "exp": now + 600},
        "x" * 48, algorithm="HS256",
    )
    unsigned = jwt.encode(
        {"sub": user["user_id"], "role": "admin", "exp": now + 600},
        None, algorithm="none",
    )

    for token in (expired, forged, unsigned):
        response = api.get(
            "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 401


def test_admin_creates_accounts_and_others_cannot(api, db, make_headers):
    admin_headers = make_headers("admin", issuer_name=None)

    created = api.post(
        "/api/admin/users",
        json={
            "email": "issuer@college.edu", "password": PASSWORD,
            "role": "issuer", "issuer_name": "Some College",
        },
        headers=admin_headers,
    )

    assert created.status_code == 201
    assert "password_hash" not in created.json()

    again = api.post(
        "/api/admin/users",
        json={"email": "ISSUER@college.edu", "password": PASSWORD,
              "role": "reviewer"},
        headers=admin_headers,
    )

    assert again.status_code == 409

    for role in ("issuer", "reviewer"):
        response = api.post(
            "/api/admin/users",
            json={"email": f"{role}2@x.edu", "password": PASSWORD,
                  "role": "reviewer"},
            headers=make_headers(role, email=f"{role}-x@example.com",
                                 issuer_name="College"),
        )

        assert response.status_code == 403


def test_account_validation(api, make_headers):
    headers = make_headers("admin", issuer_name=None)

    def create(**fields):
        body = {"email": "a@b.edu", "password": PASSWORD, "role": "issuer",
                "issuer_name": "College", **fields}

        return api.post("/api/admin/users", json=body, headers=headers)

    assert create(password="short").status_code == 422
    assert create(email="not-an-email").status_code == 422
    assert create(issuer_name=None).status_code == 422
    assert create(role="superuser").status_code == 422


def test_deactivated_user_loses_access_immediately(api, db, make_headers):
    admin_headers = make_headers("admin", issuer_name=None)

    api.post(
        "/api/admin/users",
        json={"email": "r@x.edu", "password": PASSWORD, "role": "reviewer"},
        headers=admin_headers,
    )

    session = login(api, email="r@x.edu")
    user_id = session.json()["user"]["user_id"]

    assert api.get("/api/auth/me", headers=bearer(session)).status_code == 200

    api.post(f"/api/admin/users/{user_id}/deactivate", headers=admin_headers)

    assert api.get("/api/auth/me", headers=bearer(session)).status_code == 401
    assert login(api, email="r@x.edu").status_code == 401


def test_admin_cannot_deactivate_self(api, db):
    admin = make_admin(db)
    session = login(api)

    response = api.post(
        f"/api/admin/users/{admin['user_id']}/deactivate",
        headers=bearer(session),
    )

    assert response.status_code == 400


def test_ocr_endpoint_requires_login(api):
    response = api.post(
        "/api/certificates/ocr",
        files={"file": ("c.png", b"x", "image/png")},
    )

    assert response.status_code == 401


def test_verify_is_rate_limited(api, monkeypatch):
    monkeypatch.setattr(settings, "VERIFY_RATE_LIMIT_PER_MINUTE", 2)
    verify_hits.clear()

    codes = [
        api.post(
            "/api/verify", files={"file": ("a.txt", b"x", "text/plain")}
        ).status_code
        for _ in range(3)
    ]

    assert codes == [400, 400, 429]


def test_login_without_server_secret_is_a_clear_error(api, db, monkeypatch):
    make_admin(db)
    monkeypatch.setattr(settings, "JWT_SECRET", "")

    assert login(api).status_code == 500
