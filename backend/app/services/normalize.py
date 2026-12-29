
import re
from datetime import datetime
from typing import Any


DATE_FIELDS = {
    "issue_date",
    "completion_date",
    "validity_period",
}

NUMERIC_FIELDS = {
    "grade_or_marks",
}


def normalize_date(value: str) -> tuple[str | None, bool]:
    """
    Normalize an unambiguous date to YYYY-MM-DD.

    Returns:
        (normalized_date, needs_review)
    """

    value = value.strip()

    # ISO format: YYYY-MM-DD
    try:
        parsed = datetime.strptime(value, "%Y-%m-%d")
        return parsed.strftime("%Y-%m-%d"), False
    except ValueError:
        pass

    # Numeric dates: DD-MM-YYYY, DD/MM/YYYY or DD.MM.YYYY.
    numeric_match = re.fullmatch(
        r"(\d{1,2})[./-](\d{1,2})[./-](\d{4})",
        value
    )

    if numeric_match:
        first = int(numeric_match.group(1))
        second = int(numeric_match.group(2))
        year = int(numeric_match.group(3))

        # Both interpretations are possible.
        if first <= 12 and second <= 12:
            if first != second:
                return None, True

            day = first
            month = second

        elif first > 12 and second <= 12:
            day = first
            month = second

        elif first <= 12 and second > 12:
            month = first
            day = second

        else:
            return None, True

        try:
            parsed = datetime(year, month, day)
            return parsed.strftime("%Y-%m-%d"), False
        except ValueError:
            return None, True

    # Dates containing month names.
    named_formats = [
        "%d %b %Y",
        "%d %B %Y",
        "%b %d, %Y",
        "%B %d, %Y",
    ]

    for date_format in named_formats:
        try:
            parsed = datetime.strptime(value, date_format)
            return parsed.strftime("%Y-%m-%d"), False
        except ValueError:
            continue

    return None, True


def normalize_number(value: str) -> str:
    """Remove valid thousands separators without changing other values."""

    value = re.sub(r"\s+", " ", value).strip()

    if re.fullmatch(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?", value):
        return value.replace(",", "")

    return value


def normalize_field(
    field_name: str,
    match: dict[str, Any]
) -> dict[str, Any]:
    """
    Normalize one extracted field while preserving its original text
    and supporting OCR evidence.
    """

    original_text = str(match.get("value", "")).strip()
    normalized_value = re.sub(
        r"\s+",
        " ",
        original_text
    ).strip()

    needs_review = False

    if field_name in DATE_FIELDS:
        normalized_value, needs_review = normalize_date(
            normalized_value
        )

    elif field_name in NUMERIC_FIELDS:
        normalized_value = normalize_number(normalized_value)

    source_evidence = match.get("evidence", {})

    evidence_text = source_evidence.get("text", "")
    has_evidence = bool(evidence_text.strip())

    evidence = []

    if has_evidence:
        confidence = float(source_evidence.get("confidence", 0.0))
        confidence = max(0.0, min(1.0, confidence))

        evidence.append({
            "text": evidence_text,
            "page": source_evidence.get("page", 1),
            "confidence": confidence,
        })

    # Never mark a value as extracted without supporting evidence.
    if not has_evidence:
        needs_review = True

    return {
        "value": normalized_value if not needs_review else None,
        "original_text": original_text,
        "status": "needs_review" if needs_review else "extracted",
        "confidence": (
            evidence[0]["confidence"] if evidence else None
        ),
        "evidence": evidence,
    }
