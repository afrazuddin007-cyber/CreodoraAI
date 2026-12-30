
import pymupdf
import pytesseract

from pytesseract import Output
from PIL import Image, UnidentifiedImageError
from io import BytesIO
from math import ceil


MAX_PDF_PAGES = 5
MAX_IMAGE_PIXELS = 20_000_000
MAX_PDF_PAGE_PIXELS = 6_000_000
MAX_OCR_DIMENSION = 2400
PDF_RENDER_SCALE = 2


def resize_for_ocr(image):
    """Resize an image while preserving its aspect ratio."""

    width, height = image.size
    longest_side = max(width, height)

    if longest_side > MAX_OCR_DIMENSION:
        scale = MAX_OCR_DIMENSION / longest_side

        new_size = (
            max(1, round(width * scale)),
            max(1, round(height * scale))
        )

        image = image.resize(
            new_size,
            Image.Resampling.LANCZOS
        )

    return image


def extract_page_text(image):
    """Run Tesseract OCR and return words, confidence and bounding boxes."""

    image = resize_for_ocr(image)

    results = pytesseract.image_to_data(
        image,
        lang="eng",
        config="--oem 3 --psm 6",
        output_type=Output.DICT
    )

    extracted_text = []

    for index, text in enumerate(results["text"]):
        cleaned_text = text.strip()

        if not cleaned_text:
            continue

        try:
            confidence = float(results["conf"][index])
        except (ValueError, TypeError):
            continue

        if confidence < 0:
            continue

        extracted_text.append({
            "text": cleaned_text,
            "confidence": round(confidence / 100, 3),
            "box": {
                "left": int(results["left"][index]),
                "top": int(results["top"][index]),
                "width": int(results["width"][index]),
                "height": int(results["height"][index])
            }
        })

    return extracted_text


def extract_text(file_content: bytes, file_type: str):

    extracted_pages = []

    if file_type == "application/pdf":

        try:
            pdf = pymupdf.open(
                stream=file_content,
                filetype="pdf"
            )

        except pymupdf.FileDataError as error:
            raise ValueError(
                "Invalid or corrupted PDF file."
            ) from error

        try:
            if pdf.needs_pass:
                raise ValueError(
                    "Password-protected PDFs are not supported."
                )

            if len(pdf) > MAX_PDF_PAGES:
                raise ValueError(
                    f"PDF cannot contain more than {MAX_PDF_PAGES} pages."
                )

            for page in pdf:
                width = ceil(page.rect.width * PDF_RENDER_SCALE)
                height = ceil(page.rect.height * PDF_RENDER_SCALE)

                if width * height > MAX_PDF_PAGE_PIXELS:
                    raise ValueError(
                        "A PDF page exceeds the maximum allowed render size."
                    )

            for page_number, page in enumerate(pdf):

                pix = page.get_pixmap(
                    matrix=pymupdf.Matrix(
                        PDF_RENDER_SCALE,
                        PDF_RENDER_SCALE
                    ),
                    alpha=False
                )

                image = Image.frombytes(
                    "RGB",
                    [pix.width, pix.height],
                    pix.samples
                )

                try:
                    page_text = extract_page_text(image)
                finally:
                    image.close()

                extracted_pages.append({
                    "page": page_number + 1,
                    "text": page_text
                })

        finally:
            pdf.close()

    else:

        try:
            with Image.open(BytesIO(file_content)) as source_image:

                width, height = source_image.size

                if width * height > MAX_IMAGE_PIXELS:
                    raise ValueError(
                        "Image exceeds the maximum allowed size of 20 megapixels."
                    )

                image = source_image.convert("RGB")

        except Image.DecompressionBombError as error:
            raise ValueError(
                "Image exceeds the maximum allowed size of 20 megapixels."
            ) from error

        except (UnidentifiedImageError, OSError) as error:
            raise ValueError(
                "Invalid or corrupted image file."
            ) from error

        try:
            page_text = extract_page_text(image)
        finally:
            image.close()

        extracted_pages.append({
            "page": 1,
            "text": page_text
        })

    return extracted_pages
