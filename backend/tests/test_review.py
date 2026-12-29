
from app.services.review import evaluate_review


def make_field(value, status="extracted"):
    return {
        "value": value,
        "status": status,
        "original_text": str(value) if value else None,
        "confidence": 0.96,
        "evidence": [],
    }


def test_no_review_when_required_academic_fields_are_present():

    fields = {
        "student_name": make_field("Afrazuddin Khaja"),
        "issuing_institution": make_field("Northvale University"),
        "qualification_or_course": make_field("B.Tech"),
    }

    result = evaluate_review("academic", fields)

    assert result["review_required"] is False
    assert result["review_flags"] == []


def test_flags_missing_required_field():

    fields = {
        "student_name": make_field("Afrazuddin Khaja"),
        "issuing_institution": make_field("Northvale University"),
    }

    result = evaluate_review("academic", fields)

    assert result["review_required"] is True
    assert "missing_required_field:qualification_or_course" in (
        result["review_flags"]
    )


def test_flags_required_field_needing_review():

    fields = {
        "student_name": make_field(
            None,
            status="needs_review"
        ),
        "issuing_institution": make_field("Northvale University"),
        "qualification_or_course": make_field("B.Tech"),
    }

    result = evaluate_review("academic", fields)

    assert result["review_required"] is True
    assert (
        "missing_or_unverified_required_field:student_name"
        in result["review_flags"]
    )


def test_flags_optional_field_needing_review():

    fields = {
        "student_name": make_field("Afrazuddin Khaja"),
        "issuing_institution": make_field("Northvale University"),
        "qualification_or_course": make_field("B.Tech"),
        "issue_date": make_field(None, status="needs_review"),
    }

    result = evaluate_review("academic", fields)

    assert result["review_required"] is True
    assert "field_needs_review:issue_date" in result["review_flags"]


def test_unknown_category_requires_review():

    result = evaluate_review("unknown", {})

    assert result["review_required"] is True
    assert "unknown_certificate_category" in result["review_flags"]
