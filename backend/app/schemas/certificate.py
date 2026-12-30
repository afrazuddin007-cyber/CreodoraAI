from typing import Literal

from pydantic import BaseModel

CertificateStatus = Literal["active", "revoked"]


class CertificateRecordOut(BaseModel):
    """What the issuer gets back after registering a certificate."""

    public_id: str
    issuer_name: str
    holder_name: str
    certificate_title: str | None = None
    certificate_number: str | None = None
    event_name: str | None = None
    issue_date: str | None = None
    file_sha256: str
    status: CertificateStatus
    created_at: str


class PublicCertificateOut(BaseModel):
    """What the public lookup shows. No file hash, no internal fields."""

    public_id: str
    issuer_name: str
    holder_name: str
    certificate_title: str | None = None
    event_name: str | None = None
    issue_date: str | None = None
    status: CertificateStatus
