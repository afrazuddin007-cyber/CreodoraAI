import io

from PIL import Image


def make_png(color="white"):
    buffer = io.BytesIO()
    Image.new("RGB", (40, 40), color).save(buffer, "PNG")

    return buffer.getvalue()


def register(api, headers, png=None, **overrides):
    data = {
        "holder_name": "Meera Iyer",
        "certificate_title": "Certificate of Participation",
        "event_name": "WEBXAI",
        "issue_date": "2026-12-01",
        **overrides,
    }

    return api.post(
        "/api/issuer/certificates",
        data=data,
        files={"file": ("c.png", png or make_png(), "image/png")},
        headers=headers,
    )


def test_issuer_registers_under_own_organisation(api, make_headers):
    headers = make_headers("issuer")

    response = register(api, headers)

    assert response.status_code == 201

    body = response.json()

    assert body["issuer_name"] == "MVSR Engineering College"
    assert body["public_id"].startswith("CS-")
    assert len(body["file_sha256"]) == 64
    assert body["status"] == "active"


def test_issuer_cannot_register_for_another_organisation(api, make_headers):
    headers = make_headers("issuer")

    response = register(api, headers, issuer_name="Other University")

    assert response.status_code == 403


def test_admin_must_name_the_issuer(api, make_headers):
    headers = make_headers("admin", issuer_name=None)

    assert register(api, headers).status_code == 422
    assert register(
        api, headers, issuer_name="Any College"
    ).status_code == 201


def test_login_required_and_roles_enforced(api, make_headers):
    assert register(api, {}).status_code == 401
    assert register(
        api, {"Authorization": "Bearer garbage"}
    ).status_code == 401
    assert register(
        api, make_headers("reviewer", issuer_name=None)
    ).status_code == 403


def test_rejects_same_file_twice(api, make_headers):
    headers = make_headers("issuer")
    png = make_png()

    assert register(api, headers, png=png).status_code == 201
    assert register(api, headers, png=png).status_code == 409


def test_rejects_duplicate_certificate_number(api, make_headers):
    headers = make_headers("issuer")

    assert register(
        api, headers, png=make_png("red"), certificate_number="A-1"
    ).status_code == 201
    assert register(
        api, headers, png=make_png("blue"), certificate_number="A-1"
    ).status_code == 409


def test_rejects_bad_file_and_bad_date(api, make_headers):
    headers = make_headers("issuer")

    bad = api.post(
        "/api/issuer/certificates",
        data={"holder_name": "Meera Iyer"},
        files={"file": ("c.txt", b"hello", "text/plain")},
        headers=headers,
    )

    assert bad.status_code == 400
    assert register(api, headers, issue_date="01-12-2026").status_code == 422


def test_issuer_sees_only_own_certificates(api, make_headers):
    mine = make_headers("issuer", issuer_name="College A")
    theirs = make_headers("issuer", issuer_name="College B")

    register(api, mine, png=make_png("red"))
    register(api, theirs, png=make_png("blue"))

    listing = api.get("/api/issuer/certificates", headers=mine).json()

    assert len(listing) == 1
    assert listing[0]["issuer_name"] == "College A"


def test_revoke_own_certificate_and_verify_reports_it(api, make_headers):
    headers = make_headers("issuer")
    png = make_png()

    public_id = register(api, headers, png=png).json()["public_id"]

    revoked = api.post(
        f"/api/issuer/certificates/{public_id}/revoke", headers=headers
    )

    assert revoked.status_code == 200
    assert revoked.json()["status"] == "revoked"

    check = api.post(
        "/api/verify", files={"file": ("c.png", png, "image/png")}
    ).json()

    assert check["status"] == "revoked"
    assert api.get(f"/api/verify/{public_id}").json()["status"] == "revoked"


def test_cannot_revoke_another_organisations_certificate(api, make_headers):
    owner = make_headers("issuer", issuer_name="College A")
    other = make_headers("issuer", issuer_name="College B")

    public_id = register(api, owner).json()["public_id"]

    response = api.post(
        f"/api/issuer/certificates/{public_id}/revoke", headers=other
    )

    assert response.status_code == 404


def test_actions_are_written_to_the_audit_log(api, db, make_headers):
    headers = make_headers("issuer")

    public_id = register(api, headers).json()["public_id"]
    api.post(f"/api/issuer/certificates/{public_id}/revoke", headers=headers)

    actions = [entry["action"] for entry in db.audit_log.find()]

    assert "certificate.register" in actions
    assert "certificate.revoke" in actions


def test_public_lookup_hides_internal_fields(api, make_headers):
    public_id = register(api, make_headers("issuer")).json()["public_id"]

    response = api.get(f"/api/verify/{public_id}")

    assert response.status_code == 200
    assert response.json()["holder_name"] == "Meera Iyer"
    assert "file_sha256" not in response.json()
    assert "registered_by" not in response.json()


def test_public_lookup_unknown_id(api):
    assert api.get("/api/verify/CS-AAAAA-BBBBB").status_code == 404
    assert api.get("/api/verify/not-an-id").status_code == 404
