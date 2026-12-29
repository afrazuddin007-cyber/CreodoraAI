
from app.services.normalize import (
    normalize_date,
    normalize_number,
    normalize_field,
)


def test_normalizes_iso_date():
    assert normalize_date("2026-10-15") == (
        "2026-10-15",
        False
    )


def test_normalizes_day_first_date():
    assert normalize_date("15-10-2026") == (
        "2026-10-15",
        False
    )


def test_flags_ambiguous_date():
    assert normalize_date("03/04/2026") == (
        None,
        True
    )


def test_flags_invalid_date():
    assert normalize_date("32-10-2026") == (
        None,
        True
    )


def test_normalizes_named_month_date():
    assert normalize_date("30 Sep 2026") == (
        "2026-09-30",
        False
    )


def test_normalizes_thousands_separator():
    assert normalize_number("1,234.50") == "1234.50"


def test_preserves_grade_format():
    assert normalize_number("8.74 / 10.00") == "8.74 / 10.00"


def test_normalize_field_preserves_original_text():

    match = {
        "value": "15-10-2026",
        "evidence": {
            "text": "Date of Completion 15-10-2026",
            "confidence": 0.96,
            "page": 1,
        },
    }

    result = normalize_field("completion_date", match)

    assert result["value"] == "2026-10-15"
    assert result["original_text"] == "15-10-2026"
    assert result["status"] == "extracted"
    assert result["evidence"][0]["page"] == 1
