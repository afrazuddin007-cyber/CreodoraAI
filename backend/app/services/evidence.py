
import re
from typing import Any


def normalize_evidence_text(value: str) -> str:
    """Normalize whitespace and case without correcting OCR characters."""

    return re.sub(r"\s+", " ", value).strip().casefold()


def validate_field_evidence(
    field_data: dict[str, Any]
) -> dict[str, Any]:
    """
    Verify that the original extracted text is present in its
    supporting OCR evidence.

    Unsupported values are never marked as extracted.
    """

    result = dict(field_data)

    original_text = str(
        result.get("original_text") or ""
    ).strip()

    evidence_items = result.get("evidence") or []

    if not original_text or not evidence_items:
        result["value"] = None
        result["status"] = "needs_review"
        return result

    normalized_original = normalize_evidence_text(original_text)

    supported = False

    for evidence_item in evidence_items:
        evidence_text = normalize_evidence_text(
            str(evidence_item.get("text") or "")
        )

        if normalized_original in evidence_text:
            supported = True
            break

    if not supported:
        result["value"] = None
        result["status"] = "needs_review"

    return result
