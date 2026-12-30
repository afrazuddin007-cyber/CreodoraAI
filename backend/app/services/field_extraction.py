
import re
from typing import Any

from app.schemas.extraction import DetailedExtraction

from app.services.extractors.common import (
    CommonExtractor,
    group_words_into_lines,
)
from app.services.extractors.category import classify_category
from app.services.extractors.academic import AcademicExtractor
from app.services.extractors.achievement import AchievementExtractor
from app.services.extractors.training import TrainingExtractor
from app.services.extractors.professional import ProfessionalExtractor

from app.services.normalize import normalize_field
from app.services.evidence import validate_field_evidence
from app.services.review import evaluate_review


CATEGORY_EXTRACTORS = {
    "academic": AcademicExtractor,
    "achievement": AchievementExtractor,
    "training": TrainingExtractor,
    "professional": ProfessionalExtractor,
}


def prepare_ocr_lines(
    ocr_pages: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Prepare OCR output as spatially grouped lines."""

    has_bounding_boxes = any(
        word.get("box")
        for page in ocr_pages
        for word in page.get("text", [])
    )

    if has_bounding_boxes:
        return group_words_into_lines(ocr_pages)

    # Compatibility with older OCR results and existing tests
    # that contain complete text lines without bounding boxes.
    lines = []

    for page in ocr_pages:
        for item in page.get("text", []):
            text = item.get("text", "").strip()

            if not text:
                continue

            lines.append({
                "text": text,
                "confidence": float(item.get("confidence", 0)),
                "page": page.get("page", 1),
                "box": {
                    "left": 0,
                    "top": len(lines) * 24,
                    "width": max(len(text) * 8, 1),
                    "height": 16,
                },
                "words": [],
            })

    return lines


def extract_certificate_fields(
    ocr_pages: list[dict[str, Any]]
) -> dict[str, Any]:

    lines = prepare_ocr_lines(ocr_pages)

    raw_text = "\n".join(
        line["text"] for line in lines
    )

    # 1. Classify the certificate.
    category_result = classify_category(lines)
    category = category_result["category"]

    # 2. Extract common fields.
    extracted_matches = CommonExtractor().extract(lines)

    # 3. Extract fields specific to the identified category.
    extractor_class = CATEGORY_EXTRACTORS.get(category)

    if extractor_class:
        category_matches = extractor_class().extract(lines)
        extracted_matches.update(category_matches)

    # 4. Student name fallback.
    if "student_name" not in extracted_matches:
        for line in lines:
            match = re.search(
                r"(?:Mr\.?|Ms\.?|Mrs\.?)\s*:\s*"
                r"([A-Z][A-Z ]+?)\s*\(",
                line["text"],
                re.IGNORECASE,
            )

            if match:
                extracted_matches["student_name"] = {
                    "value": match.group(1).strip(),
                    "evidence": line,
                }
                break

    # 5. Training-course fallback.
    if "qualification_or_course" not in extracted_matches:
        for index, line in enumerate(lines):
            match = re.search(
                r"successfully completed the training on\s*(.+)",
                line["text"],
                re.IGNORECASE,
            )

            if not match:
                continue

            course = match.group(1).strip()
            evidence = line

            if index + 1 < len(lines):
                next_line = lines[index + 1]

                if re.fullmatch(
                    r"Module\s*:?",
                    next_line["text"],
                    re.IGNORECASE,
                ):
                    course += " Module"

                    evidence = {
                        **line,
                        "text": (
                            line["text"] + " " + next_line["text"]
                        ),
                        "confidence": min(
                            line["confidence"],
                            next_line["confidence"],
                        ),
                    }

            extracted_matches["qualification_or_course"] = {
                "value": course,
                "evidence": evidence,
            }
            break

    # 6. Issuing-authority fallback.
    if "issuing_authority" not in extracted_matches:
        for line in lines:
            match = re.search(
                r"(Government of [A-Z][A-Za-z ]+)",
                line["text"],
            )

            if match:
                extracted_matches["issuing_authority"] = {
                    "value": match.group(1).strip(),
                    "evidence": line,
                }
                break

    # 7. Normalize fields and validate their supporting evidence.
    detailed_fields = {}

    for field_name, match in extracted_matches.items():
        normalized = normalize_field(
            field_name,
            match,
        )

        detailed_fields[field_name] = validate_field_evidence(
            normalized
        )

    # 8. Evaluate missing required fields and review conditions.
    review_result = evaluate_review(
        category,
        detailed_fields,
    )

    review_flags = review_result["review_flags"]

    # 9. Build detailed extraction using the Pydantic schema.
    detailed_result = DetailedExtraction(
        certificate_category=category,
        fields=detailed_fields,
        review_required=review_flags,
    ).model_dump()

    # 10. Preserve the existing legacy response fields.
    legacy_fields = {
        "certificate_category": (
            category if category != "unknown" else None
        ),
        "student_name": None,
        "issuing_institution": None,
        "issuing_authority": None,
        "certificate_number": None,
        "unique_id": None,
        "qualification_or_course": None,
        "issue_date": None,
        "completion_date": None,
        "grade_or_marks": None,
        "certificate_type": None,
    }

    field_confidence = {}
    field_evidence = {}

    for field_name, field_data in detailed_fields.items():

        if field_data["status"] == "extracted":

            # Preserve the original date format in legacy fields.
            if field_name in {"issue_date", "completion_date"}:
                legacy_fields[field_name] = (
                    field_data["original_text"]
                )
            else:
                legacy_fields[field_name] = field_data["value"]

        else:
            legacy_fields[field_name] = None

        if field_data.get("confidence") is not None:
            field_confidence[field_name] = (
                field_data["confidence"]
            )

        if field_data.get("evidence"):
            field_evidence[field_name] = [
                item["text"]
                for item in field_data["evidence"]
            ]

    # 11. Preserve certificate type.
    if category != "unknown":
        legacy_fields["certificate_type"] = (
            category + " certificate"
        )

    # 12. Preserve category ambiguity information.
    ambiguous_fields = {}

    if category == "unknown" and category_result["scores"]:
        ambiguous_fields["certificate_category"] = list(
            category_result["scores"].keys()
        )

    # 13. Flag low-confidence fields.
    for field_name, confidence in field_confidence.items():
        if confidence < 0.70:
            review_flags.append(
                f"low_confidence:{field_name}"
            )

    review_flags = list(dict.fromkeys(review_flags))
    detailed_result["review_required"] = list(review_flags)

    # 14. Return both legacy and detailed extraction results.
    return {
        "raw_text": raw_text,
        "ocr_confidence": lines,
        "field_confidence": field_confidence,
        "field_evidence": field_evidence,
        "ambiguous_fields": ambiguous_fields,
        "review_required": review_flags,
        "fields_detailed": detailed_result,
        **legacy_fields,
    }
