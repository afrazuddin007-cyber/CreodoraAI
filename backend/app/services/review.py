
from typing import Any


REQUIRED_FIELDS = {
    "academic": [
        "student_name",
        "issuing_institution",
        "qualification_or_course",
    ],
    "achievement": [
        "issuing_institution",
    ],
    "training": [
        "student_name",
        "issuing_institution",
        "training_title",
    ],
    "professional": [
        "student_name",
        "issuing_institution",
        "professional_title",
    ],
}


REQUIRED_ALTERNATIVES = {
    "achievement": [
        ("student_name", "team_name"),
        (
            "achievement_title",
            "position_or_rank",
            "project_or_event",
            "event_name",
            "certificate_title",
        ),
    ],
}


def is_extracted(field_data: Any) -> bool:
    """Check whether a field contains a supported extracted value."""

    return (
        isinstance(field_data, dict)
        and field_data.get("status") == "extracted"
        and field_data.get("value") is not None
    )


def evaluate_review(
    category: str,
    fields: dict[str, Any]
) -> dict[str, Any]:
    """Identify missing required fields and fields needing review."""

    review_flags = []

    required_fields = REQUIRED_FIELDS.get(category)

    if required_fields is None:
        review_flags.append("unknown_certificate_category")
        required_fields = []

    for field_name in required_fields:

        if field_name not in fields:
            review_flags.append(
                f"missing_required_field:{field_name}"
            )

        elif not is_extracted(fields[field_name]):
            review_flags.append(
                f"missing_or_unverified_required_field:{field_name}"
            )

    alternative_groups = REQUIRED_ALTERNATIVES.get(category, [])

    for alternatives in alternative_groups:

        if not any(
            is_extracted(fields.get(field_name))
            for field_name in alternatives
        ):
            review_flags.append(
                "missing_required_alternative:"
                + "|".join(alternatives)
            )

    for field_name, field_data in fields.items():

        if not isinstance(field_data, dict):
            continue

        if field_data.get("status") == "needs_review":
            review_flags.append(
                f"field_needs_review:{field_name}"
            )

    review_flags = list(dict.fromkeys(review_flags))

    return {
        "review_required": bool(review_flags),
        "review_flags": review_flags,
    }
