# CredShield AI API (v0.1, shared contract)

Base URL (local): `http://127.0.0.1:8000`  
Interactive docs: `/docs`

Errors always look like `{"detail": "message"}`.

## Verification statuses

| Status | Meaning |
|---|---|
| `verified` | File SHA-256 matches the issuer's registered hash |
| `record_matched` | Details match an issuer record, file not confirmed |
| `mismatch` | A detail differs from the record |
| `needs_review` | Unclear reading or close match, a human must check |
| `unverifiable` | No trusted record exists. This does NOT mean fake |
| `revoked` | The issuer has withdrawn this certificate |

## Login and roles

Roles: `admin`, `issuer`, `reviewer`. Send the token on every protected call:
`Authorization: Bearer <access_token>`

Errors: `401` not logged in or token invalid/expired, `403` role not allowed, `429` too many attempts.

### POST /api/auth/login  (public)
JSON body: `{"email": "issuer@college.edu", "password": "..."}`

200:
```json
{
  "access_token": "eyJhbGciOi...",
  "token_type": "bearer",
  "expires_in": 28800,
  "user": {"user_id": "a1b2...", "email": "issuer@college.edu", "role": "issuer", "issuer_name": "MVSR Engineering College"}
}
```
401 with the same message for a wrong password or an unknown email. After 5 failed attempts the account is locked for 15 minutes (429).
Keep the token in memory (or sessionStorage) and send the user to the login page on any 401.

### GET /api/auth/me  (any role)
Returns the `user` object above.

### Admin only
- `POST /api/admin/users`: `{"email","password" (10-72 chars),"role","issuer_name" (required for issuer)}` -> 201 user. 409 if the email exists.
- `GET /api/admin/users`: list users.
- `POST /api/admin/users/{user_id}/deactivate`: the user loses access immediately.

## Certificates

### POST /api/issuer/certificates  (issuer, admin)
multipart/form-data: `file` (pdf/png/jpg, max 10 MB), `holder_name`,
optional `certificate_title`, `certificate_number`, `event_name`, `issue_date` (YYYY-MM-DD).
Issuers are registered under their own organisation automatically (`issuer_name` is ignored or rejected with 403 if it differs). Admins must send `issuer_name`.

201:
```json
{
  "public_id": "CS-7KQ2M-X9WD4",
  "issuer_name": "MVSR Engineering College",
  "holder_name": "Meera Iyer",
  "certificate_title": "Certificate of Participation",
  "certificate_number": null,
  "event_name": "WEBXAI",
  "issue_date": "2026-12-01",
  "file_sha256": "9f2c...64 hex chars",
  "status": "active",
  "created_at": "2026-12-30T08:00:00+00:00"
}
```
Errors: 400 bad file, 401, 403, 409 already registered, 422 bad date or missing field.

### GET /api/issuer/certificates?limit=50&skip=0  (issuer, admin)
List of the objects above, newest first. Issuers see only their organisation's certificates; admins see all.

### POST /api/issuer/certificates/{public_id}/revoke  (issuer, admin)
Returns the updated record with `"status": "revoked"`. 404 if it doesn't exist or belongs to another organisation.
Revoked certificates verify as `revoked`.

### GET /api/verify/{public_id}  (public, for QR)
200:
```json
{
  "public_id": "CS-7KQ2M-X9WD4",
  "issuer_name": "MVSR Engineering College",
  "holder_name": "Meera Iyer",
  "certificate_title": "Certificate of Participation",
  "event_name": "WEBXAI",
  "issue_date": "2026-12-01",
  "status": "active"
}
```
404 if the ID is unknown.

### POST /api/certificates/ocr  (any logged-in role)
OCR and field extraction for one file. Returns `extracted_fields`. Not needed for the normal flow.

### POST /api/verify  (public)
multipart/form-data: `file` (pdf/png/jpg, max 10 MB). The file itself is never stored, only its hash and the result.
Rate limited to 20 requests per minute per IP (429 with `Retry-After`).

200:
```json
{
  "verification_id": "3f9a1c2b7d10",
  "status": "mismatch",
  "hash_match": false,
  "reasons": ["Holder name: registered 'Meera Iyer', certificate shows 'Rohan Das'."],
  "matched_record": {
    "public_id": "CS-7KQ2M-X9WD4", "issuer_name": "MVSR Engineering College",
    "holder_name": "Meera Iyer", "certificate_title": "Certificate of Participation",
    "event_name": "WEBXAI", "issue_date": null, "status": "active"
  },
  "comparisons": [
    {"field": "holder_name", "label": "Holder name", "registered": "Meera Iyer", "found": "Rohan Das", "result": "mismatch"},
    {"field": "issuer_name", "label": "Issuer", "registered": "MVSR Engineering College", "found": "MVSR Engineering College", "result": "match"}
  ],
  "extracted": {"holder_name": "Rohan Das", "issuer_name": "MVSR ENGINEERING COLLEGE", "certificate_number": null,
                "event_name": "WEBXAI", "certificate_title": null, "issue_date": null},
  "review_required": [],
  "file_sha256": "9f2c...64 hex chars",
  "review_state": null
}
```
`review_state` is `"pending"` when the status is `needs_review` (the case is now in the reviewers' queue), otherwise `null`.
`comparisons[].result` is one of `match`, `close` (looks like an OCR misreading), `mismatch`, `not_found`.  
`matched_record` is `null` when status is `unverifiable`. For a `verified` result `comparisons` is empty.  
UI tip: show `status` as a badge, `reasons` as a list, and `comparisons` as a table.

How the status is decided:
- Same file bytes as a registered file: `verified` (or `revoked`).
- Otherwise the certificate text is compared with registered records. A record is only considered when the certificate shows its certificate number or CS-ID, or when issuer plus holder/event match.
- If a certificate number or CS-ID matched and another field differs: `mismatch`.
- Without a number or ID an edited name can't be told apart from a different recipient, so the result is `needs_review`.
- Tip for issuers: print the CS-ID on each certificate. That makes verification much stronger.

### GET /api/verify/result/{verification_id}  (public)
Lets the person who uploaded check back after a human review. The `verification_id` comes from the `/api/verify` response. Show it to the user so they can return later.
```json
{
  "verification_id": "3f9a1c2b7d10e4a8",
  "status": "needs_review",
  "review_state": "pending",
  "final_status": null,
  "decided_at": null,
  "created_at": "2026-12-31T10:00:00+00:00"
}
```
`review_state`: `null`, `pending`, `approved`, `rejected`.
`final_status`: same as `status` for confident results; after review it is `record_matched` (approved) or `mismatch` (rejected); `null` while pending.
It never includes reasons or registered values. 404 if unknown.

## Review queue (reviewer, admin)

### GET /api/reviews?state=pending&limit=50&skip=0
`state`: `pending` (default, oldest first), `approved`, `rejected`, `all` (newest first).
```json
{
  "total": 1,
  "items": [{
    "review_id": "a1b2c3d4e5f6",
    "verification_id": "3f9a1c2b7d10e4a8",
    "state": "pending",
    "reasons": ["Holder name: registered 'Meera Iyer', certificate shows 'Rohan Das'."],
    "matched_record": {"public_id": "CS-7KQ2M-X9WD4", "issuer_name": "MVSR Engineering College", "holder_name": "Meera Iyer", "status": "active"},
    "created_at": "2026-12-31T10:00:00+00:00",
    "decided_at": null, "decided_by_email": null, "note": null
  }]
}
```

### GET /api/reviews/{review_id}
Everything in the list item plus `comparisons`, `extracted`, `file_sha256` and `file_available` (true while the file is still stored).

### GET /api/reviews/{review_id}/file
The uploaded certificate (image or PDF) with its real content type, so the reviewer can see it next to the comparison table. The frontend must call this with the Authorization header (fetch as a blob and use an object URL). An `<img src>` can't send the header. The file is kept only while the review is pending (and at most 14 days). After a decision it is deleted and this returns 404.

### POST /api/reviews/{review_id}/decision
```json
{"decision": "approve", "note": "Confirmed with the issuer"}
```
`decision`: `approve` or `reject`. A `note` is required to reject (422 otherwise). 409 if already decided, 404 if unknown.
Returns the updated review.

## Admin dashboard

### GET /api/stats  (reviewer, admin)
```json
{
  "certificates": 12, "revoked_certificates": 1, "verifications": 40,
  "verifications_by_status": {"verified": 20, "record_matched": 8, "mismatch": 3, "needs_review": 5, "unverifiable": 4, "revoked": 0},
  "pending_reviews": 2
}
```

### GET /api/audit?action=review.decide&limit=50&skip=0  (admin)
`{"total": 3, "items": [{"action": "review.decide", "actor": {"user_id","email","role"}, "target": "a1b2c3d4e5f6", "details": {"decision": "approve"}, "created_at": "..."}]}`
Newest first. Actions: `auth.login`, `auth.login_failed`, `user.create`, `user.deactivate`, `certificate.register`, `certificate.revoke`, `review.decide`.

## Planned (shape may change, tell the backend before building on these)
- QR code image for a certificate
