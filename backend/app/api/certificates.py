import logging

from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from fastapi.concurrency import run_in_threadpool

from app.api.deps import get_current_user
from app.services.pipeline import process_certificate


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/certificates",
    tags=["Certificates"]
)

MAX_FILE_SIZE = 10 * 1024 * 1024

ALLOWED_TYPES = {
    "application/pdf": ".pdf",
    "image/png": ".png",
    "image/jpeg": ".jpg"
}


def validate_file(content, content_type):

    if content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, PNG and JPEG files are allowed."
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size must not exceed 10 MB."
        )

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty."
        )

    file_extension = ALLOWED_TYPES[content_type]

    if file_extension == ".pdf" and not content.startswith(b"%PDF-"):
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file signature."
        )

    if file_extension == ".png" and not content.startswith(b"\x89PNG\r\n\x1a\n"):
        raise HTTPException(
            status_code=400,
            detail="Invalid PNG file signature."
        )

    if file_extension == ".jpg" and not content.startswith(b"\xff\xd8\xff"):
        raise HTTPException(
            status_code=400,
            detail="Invalid JPEG file signature."
        )


@router.post("/upload")
async def upload_certificate(file: UploadFile = File(...)):

    content = await file.read(MAX_FILE_SIZE + 1)

    validate_file(content, file.content_type)

    return {
        "message": "Certificate received successfully",
        "filename": file.filename,
        "content_type": file.content_type,
        "size_bytes": len(content)
    }


@router.post("/ocr")
async def process_uploaded_certificate(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user),
):

    content = await file.read(MAX_FILE_SIZE + 1)

    validate_file(content, file.content_type)

    try:
        # OCR is blocking, so keep it off the event loop.
        result = await run_in_threadpool(
            process_certificate,
            content,
            file.content_type
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    except Exception:
        logger.exception("Certificate OCR processing failed")

        raise HTTPException(
            status_code=500,
            detail="An error occurred while processing the certificate."
        )

    return {
        "message": "OCR and field extraction completed",
        "filename": file.filename,
        "pages": result["pages"],
        "extracted_fields": result["extracted_fields"]
    }