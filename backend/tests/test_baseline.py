
import pymupdf
import pytest
import pytesseract

from io import BytesIO
from PIL import Image

from app.services.ocr_service import resize_for_ocr
from fastapi.testclient import TestClient
from app.main import app
from app.api.deps import get_current_user


client = TestClient(app)


@pytest.fixture(autouse=True)
def logged_in_user():
    """The OCR endpoint requires login; these tests are about OCR."""
    app.dependency_overrides[get_current_user] = lambda: {
        "user_id": "t", "role": "admin", "email": "t@example.com"
    }

    yield

    app.dependency_overrides.clear()


def test_root_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["message"] == "CredShield AI Backend is running"


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_upload_accepts_valid_pdf():
    document = pymupdf.open()
    document.new_page()
    pdf_content = document.tobytes()
    document.close()

    response = client.post(
        "/api/certificates/upload",
        files={"file": ("sample.pdf", pdf_content, "application/pdf")}
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Certificate received successfully"


def test_upload_rejects_empty_file():
    response = client.post(
        "/api/certificates/upload",
        files={"file": ("empty.pdf", b"", "application/pdf")}
    )

    assert response.status_code == 400


def test_upload_rejects_invalid_pdf_signature():
    response = client.post(
        "/api/certificates/upload",
        files={"file": ("fake.pdf", b"not a pdf", "application/pdf")}
    )

    assert response.status_code == 400


def test_upload_rejects_file_over_10mb():
    oversized_content = b"%PDF-" + b"A" * (10 * 1024 * 1024)

    response = client.post(
        "/api/certificates/upload",
        files={
            "file": ("large.pdf", oversized_content, "application/pdf")
        }
    )

    assert response.status_code == 413


def test_ocr_rejects_corrupted_pdf():
    response = client.post(
        "/api/certificates/ocr",
        files={
            "file": (
                "corrupted.pdf",
                b"%PDF-this-is-not-a-valid-pdf",
                "application/pdf"
            )
        }
    )

    assert response.status_code == 400


def test_tesseract_is_available():
    assert pytesseract.get_tesseract_version() is not None


def test_resize_for_ocr_limits_longest_dimension():
    image = Image.new("RGB", (4000, 2000))

    resized = resize_for_ocr(image)

    assert max(resized.size) == 2400
    assert resized.size == (2400, 1200)

    image.close()
    resized.close()


def test_ocr_rejects_image_over_20_megapixels():
    image = Image.new("RGB", (5000, 5000))

    image_buffer = BytesIO()
    image.save(image_buffer, format="PNG")
    image.close()

    response = client.post(
        "/api/certificates/ocr",
        files={
            "file": (
                "oversized.png",
                image_buffer.getvalue(),
                "image/png"
            )
        }
    )

    assert response.status_code == 400
    assert "20 megapixels" in response.json()["detail"]


def test_ocr_rejects_pdf_page_over_6_megapixels():
    document = pymupdf.open()
    document.new_page(width=2000, height=2000)

    pdf_content = document.tobytes()
    document.close()

    response = client.post(
        "/api/certificates/ocr",
        files={
            "file": (
                "oversized_page.pdf",
                pdf_content,
                "application/pdf"
            )
        }
    )

    assert response.status_code == 400
    assert "maximum allowed render size" in response.json()["detail"]
