from app.services.field_extraction import extract_certificate_fields


def test_extracts_fields_from_sample_certificate():

    ocr_pages = [
        {
            "page": 1,
            "text": [
                {"text": "Government of Telangana", "confidence": 0.98},
                {"text": "Certificate No: TG123/456/2026", "confidence": 0.96},
                {"text": "Mr: AFRAZUDDIN KHAJA (Student)", "confidence": 0.95},
                {"text": "Unique Id: ABC123456", "confidence": 0.97},
                {"text": "Date of Completion", "confidence": 0.94},
                {"text": "15-10-2026", "confidence": 0.96},
                {"text": "Successfully completed the training on Python", "confidence": 0.95},
                {"text": "Module", "confidence": 0.93},
                {"text": "Training Certificate", "confidence": 0.97}
            ]
        }
    ]

    result = extract_certificate_fields(ocr_pages)

    assert result["student_name"] == "AFRAZUDDIN KHAJA"
    assert result["certificate_number"] == "TG123/456/2026"
    assert result["unique_id"] == "ABC123456"
    assert result["issuing_authority"] == "Government of Telangana"
    assert result["completion_date"] == "15-10-2026"
    assert result["qualification_or_course"] == "Python Module"
    assert result["certificate_category"] == "training"