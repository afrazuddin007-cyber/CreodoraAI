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

## Done

### POST /api/issuer/certificates  (issuer)
Header: `X-Issuer-Key: <key>` (temporary, replaced by login in phase 3)  
multipart/form-data: `file` (pdf/png/jpg, max 10 MB), `issuer_name`, `holder_name`,
optional `certificate_title`, `certificate_number`, `event_name`, `issue_date` (YYYY-MM-DD)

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
Errors: 400 bad file, 401 bad key, 409 already registered, 422 bad date.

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

### POST /api/certificates/ocr
Existing OCR and extraction endpoint (file upload). Returns `extracted_fields`.

### POST /api/verify  (public)
multipart/form-data: `file` (pdf/png/jpg, max 10 MB). The file itself is never stored, only its hash and the result.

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
  "file_sha256": "9f2c...64 hex chars"
}
```
`comparisons[].result` is one of `match`, `close` (looks like an OCR misreading), `mismatch`, `not_found`.  
`matched_record` is `null` when status is `unverifiable`. For a `verified` result `comparisons` is empty.  
UI tip: show `status` as a badge, `reasons` as a list, and `comparisons` as a table.

How the status is decided:
- Same file bytes as a registered file: `verified` (or `revoked`).
- Otherwise the certificate text is compared with registered records. A record is only considered when the certificate shows its certificate number or CS-ID, or when issuer plus holder/event match.
- If a certificate number or CS-ID matched and another field differs: `mismatch`.
- Without a number or ID an edited name can't be told apart from a different recipient, so the result is `needs_review`.
- Tip for issuers: print the CS-ID on each certificate. That makes verification much stronger.

## Planned (shape may change, tell the backend before building on these)
- `POST /api/auth/login`, `GET /api/reviews`, `POST /api/reviews/{id}/decision`, `GET /api/audit`
