
from app.services.evidence import (
    normalize_evidence_text,
    validate_field_evidence,
)


def test_normalizes_evidence_text():
    assert normalize_evidence_text(
        "  STUDENT   NAME:  Afrazuddin  "
    ) == "student name: afrazuddin"


def test_accepts_value_supported_by_evidence():

    field = {
        "value": "Afrazuddin Khaja",
        "original_text": "Afrazuddin Khaja",
        "status": "extracted",
        "confidence": 0.96,
        "evidence": [
            {
                "text": "Student Name: AFRAZUDDIN KHAJA",
                "page": 1,
                "confidence": 0.96,
            }
        ],
    }

    result = validate_field_evidence(field)

    assert result["value"] == "Afrazuddin Khaja"
    assert result["status"] == "extracted"


def test_rejects_value_not_supported_by_evidence():

    field = {
        "value": "Afrazuddin Khaja",
        "original_text": "Afrazuddin Khaja",
        "status": "extracted",
        "confidence": 0.96,
        "evidence": [
            {
                "text": "Student Name: Ahmed Khan",
                "page": 1,
                "confidence": 0.96,
            }
        ],
    }

    result = validate_field_evidence(field)

    assert result["value"] is None
    assert result["status"] == "needs_review"


def test_flags_missing_evidence():

    field = {
        "value": "TG123456",
        "original_text": "TG123456",
        "status": "extracted",
        "confidence": 0.95,
        "evidence": [],
    }

    result = validate_field_evidence(field)

    assert result["value"] is None
    assert result["status"] == "needs_review"


def test_does_not_correct_unsupported_ocr_characters():

    field = {
        "value": "TG123456",
        "original_text": "TG123456",
        "status": "extracted",
        "confidence": 0.95,
        "evidence": [
            {
                "text": "Certificate Number: TG12O456",
                "page": 1,
                "confidence": 0.95,
            }
        ],
    }

    result = validate_field_evidence(field)

    assert result["value"] is None
    assert result["status"] == "needs_review"
