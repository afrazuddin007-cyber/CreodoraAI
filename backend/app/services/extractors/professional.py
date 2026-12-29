
from typing import Any

from app.services.extractors.common import find_label_values


class ProfessionalExtractor:
    """Extract fields specific to professional certifications and licences."""

    LABELS = {
        "professional_title": (
            r"\b(?:certification\s+title|certificate\s+title|"
            r"professional\s+qualification|certification|"
            r"licence|license)\b\s*[:=-]?"
        ),
        "certifying_body": (
            r"\b(?:certifying\s+body|certification\s+authority|"
            r"awarding\s+body|accrediting\s+body|"
            r"issued\s+by)\b\s*[:=-]?"
        ),
        "license_number": (
            r"\b(?:licen[cs]e\s+(?:no|number)|"
            r"registration\s+(?:no|number)|"
            r"credential\s+id)\b\.?\s*[:=-]?"
        ),
        "validity_period": (
            r"\b(?:valid\s+until|expiry\s+date|"
            r"expiration\s+date|validity)\b\s*[:=-]?"
        ),
    }

    def extract(self, lines: list[dict[str, Any]]) -> dict:
        extracted = {}

        for field, label_pattern in self.LABELS.items():
            matches = find_label_values(lines, label_pattern)

            if matches:
                extracted[field] = matches[0]

        return extracted
