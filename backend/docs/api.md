# CredShield AI API (v0.1, shared contract)

Base URL (local): `http://127.0.0.1:8000`  
Interactive docs: `/docs`

Errors always look like `{"detail": "message"}`.

## Verification statuses (used from phase 2)

| Status | Meaning |
|---|---|
| `verified` | File SHA-256 matches the issuer's registered hash |
| `record_matched` | Details match an issuer record, file not confirmed |
| `mismatch` | A detail differs from the record |
| `needs_review` | Unclear reading or close match, a human must check |
| `unverifiable` | No trusted record exists. This does NOT mean fake |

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

## Planned (shape may change, tell the backend before building on these)
- `POST /api/verify` upload a file, get status, per-field comparison, reasons
- `POST /api/auth/login`, `GET /api/reviews`, `POST /api/reviews/{id}/decision`, `GET /api/audit`
