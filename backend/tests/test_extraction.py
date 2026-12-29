
from app.services.field_extraction import extract_certificate_fields


def make_word(text, x, y, confidence=0.96):
    """Create a Tesseract-style OCR word."""

    return {
        "text": text,
        "confidence": confidence,
        "box": {
            "left": x,
            "top": y,
            "width": max(len(text) * 8, 8),
            "height": 16,
        },
    }


def make_ocr_line(text, y):
    """Convert a text line into word-level OCR output."""

    words = []
    x = 20

    for word in text.split():
        words.append(make_word(word, x, y))
        x += len(word) * 8 + 10

    return words


def make_ocr_pages(lines):
    """Build a page containing spatially separated OCR lines."""

    words = []

    for index, line in enumerate(lines):
        words.extend(
            make_ocr_line(line, index * 35 + 20)
        )

    return [
        {
            "page": 1,
            "text": words,
        }
    ]


def test_extracts_common_fields_from_word_boxes():

    ocr_pages = make_ocr_pages([
        "Training Certificate",
        "Student Name: Afrazuddin Khaja",
        "Issuing Institution: Northvale Academy",
        "Certificate No: TG123456",
        "Successfully completed the training on Python",
    ])

    result = extract_certificate_fields(ocr_pages)

    assert result["certificate_category"] == "training"
    assert result["student_name"] == "Afrazuddin Khaja"
    assert result["issuing_institution"] == "Northvale Academy"
    assert result["certificate_number"] == "TG123456"


def test_detailed_fields_include_supporting_evidence():

    ocr_pages = make_ocr_pages([
        "Training Certificate",
        "Student Name: Afrazuddin Khaja",
        "Issuing Institution: Northvale Academy",
        "Certificate No: TG123456",
        "Successfully completed the training on Python",
    ])

    result = extract_certificate_fields(ocr_pages)

    detailed_fields = result["fields_detailed"]["fields"]

    student_name = detailed_fields["student_name"]

    assert student_name["value"] == "Afrazuddin Khaja"
    assert student_name["status"] == "extracted"
    assert student_name["evidence"]


def test_no_extracted_value_without_evidence():

    ocr_pages = make_ocr_pages([
        "Training Certificate",
        "Student Name: Afrazuddin Khaja",
        "Issuing Institution: Northvale Academy",
        "Certificate No: TG123456",
        "Successfully completed the training on Python",
    ])

    result = extract_certificate_fields(ocr_pages)

    detailed_fields = result["fields_detailed"]["fields"]

    for field_data in detailed_fields.values():
        if field_data["status"] == "extracted":
            assert field_data["value"] is not None
            assert field_data["evidence"]


def test_unknown_category_is_flagged_for_review():

    ocr_pages = make_ocr_pages([
        "Certificate of Participation",
        "Presented to Afrazuddin Khaja",
    ])

    result = extract_certificate_fields(ocr_pages)

    assert result["certificate_category"] is None
    assert "unknown_certificate_category" in (
        result["review_required"]
    )
