import io

import pytest
from PIL import Image

from app.services.extractors.common import group_words_into_lines
from app.services.field_extraction import extract_certificate_fields
from app.services.ocr_service import extract_text


def row(text, x, y, confidence=0.96):
    words = []
    for token in text.split():
        words.append({
            "text": token,
            "confidence": confidence,
            "box": {"left": x, "top": y, "width": len(token) * 22, "height": 40},
        })
        x += len(token) * 22 + 18
    return words


def pages(*rows):
    return [{"page": 1, "text": [w for r in rows for w in r]}]


def test_splits_columns_and_drops_borders():
    lines = group_words_into_lines(pages(
        row("|", 40, 200), row("CASTELLAN INSTITUTE", 700, 200), row("|", 2279, 200),
        row("Meera Iyer", 200, 570), row("CI-22-0091", 1500, 570),
    ))
    assert [line["text"] for line in lines] == [
        "CASTELLAN INSTITUTE", "Meera Iyer", "CI-22-0091"
    ]


def test_reads_widely_spaced_value_beside_label():
    result = extract_certificate_fields(pages(
        row("Certificate No:", 200, 100), row("AB-1234", 900, 100),
    ))
    assert result["certificate_number"] == "AB-1234"


def test_low_confidence_flags_appear_in_detailed_result():
    result = extract_certificate_fields(pages(
        row("Student Name: Meera Iyer", 100, 100, 0.5),
    ))
    assert "low_confidence:student_name" in result["fields_detailed"]["review_required"]


def test_huge_image_is_a_client_error():
    buffer = io.BytesIO()
    Image.new("1", (20000, 10000)).save(buffer, "PNG")
    with pytest.raises(ValueError):
        extract_text(buffer.getvalue(), "image/png")


def test_participation_certificate_with_logo_noise():
    result = extract_certificate_fields(pages(
        row("SAMPLE ENGINEERING COLLEGE", 400, 50) + row("=", 1100, 50, 0.48) + row("sss.", 1160, 50, 0.05),
        row("Affiliated to Sample University", 500, 150),
        row("NBA Accredited Courses", 500, 210),
        row("CERTIFICATE OF PARTICIPATION", 450, 700),
        row("THIS CERTIFICATE IS PRESENTED TO", 450, 790),
        row("Meera Iyer", 650, 870),
        row("For actively participating in CODEFEST, a web challenge", 400, 1000),
    ))
    assert result["certificate_category"] == "achievement"
    assert result["issuing_institution"] == "SAMPLE ENGINEERING COLLEGE"
    assert result["student_name"] == "Meera Iyer"
    assert result["event_name"] == "CODEFEST"
