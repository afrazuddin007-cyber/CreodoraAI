
from typing import Any

from app.services.ocr_service import extract_text
from app.services.field_extraction import extract_certificate_fields


def process_certificate(
    file_content: bytes,
    file_type: str
) -> dict[str, Any]:
    """Run OCR and structured field extraction for a certificate."""

    pages = extract_text(
        file_content,
        file_type
    )

    extracted_fields = extract_certificate_fields(pages)

    return {
        "pages": pages,
        "extracted_fields": extracted_fields,
    }
