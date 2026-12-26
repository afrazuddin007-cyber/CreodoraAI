from fastapi import APIRouter, UploadFile, File, HTTPException

router = APIRouter(prefix="/api/certificates", tags=["Certificates"])

MAX_FILE_SIZE = 10 * 1024 * 1024

ALLOWED_TYPES = {
    "application/pdf": ".pdf",
    "image/png": ".png",
    "image/jpeg": ".jpg"
}


@router.post("/upload")
async def upload_certificate(file: UploadFile = File(...)):

    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, PNG and JPEG files are allowed."
        )

    content = await file.read(MAX_FILE_SIZE + 1)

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
    file_extension = ALLOWED_TYPES[file.content_type]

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

    return {
        "message": "Certificate received successfully",
        "filename": file.filename,
        "content_type": file.content_type,
        "size_bytes": len(content)
    }