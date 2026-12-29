import shutil
from pathlib import Path

import pytesseract
from PIL import Image


tesseract_path = shutil.which("tesseract")

if not tesseract_path:
    windows_path = Path(
        r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    )

    if windows_path.exists():
        tesseract_path = str(windows_path)

if not tesseract_path:
    raise RuntimeError("Tesseract OCR executable was not found.")

pytesseract.pytesseract.tesseract_cmd = tesseract_path


def extract_page_text(image: Image.Image) -> list:
    """Run Tesseract and return text regions with confidence values."""

    image = image.convert("RGB")

    data = pytesseract.image_to_data(
        image,
        lang="eng",
        config="--psm 3",
        output_type=pytesseract.Output.DICT,
    )

    results = []

    for index, word in enumerate(data["text"]):
        word = word.strip()

        if not word:
            continue

        try:
            confidence = float(data["conf"][index])
        except (ValueError, TypeError):
            continue

        if confidence < 0:
            continue

        results.append({
            "text": word,
            "confidence": round(confidence / 100, 3),
        })

    return results