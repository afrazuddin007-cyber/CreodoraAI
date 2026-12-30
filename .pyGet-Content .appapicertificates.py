[1mdiff --git a/backend/app/api/certificates.py b/backend/app/api/certificates.py[m
[1mindex 01ad546..f5fa73c 100644[m
[1m--- a/backend/app/api/certificates.py[m
[1m+++ b/backend/app/api/certificates.py[m
[36m@@ -1,5 +1,10 @@[m
[32m+[m
 from fastapi import APIRouter, UploadFile, File, HTTPException[m
 [m
[32m+[m[32mfrom app.services.ocr_service import extract_text[m
[32m+[m[32mfrom app.services.field_extraction import extract_certificate_fields[m
[32m+[m
[32m+[m
 router = APIRouter(prefix="/api/certificates", tags=["Certificates"])[m
 [m
 MAX_FILE_SIZE = 10 * 1024 * 1024[m
[36m@@ -11,17 +16,14 @@[m [mALLOWED_TYPES = {[m
 }[m
 [m
 [m
[31m-@router.post("/upload")[m
[31m-async def upload_certificate(file: UploadFile = File(...)):[m
[32m+[m[32mdef validate_file(content, content_type):[m
 [m
[31m-    if file.content_type not in ALLOWED_TYPES:[m
[32m+[m[32m    if content_type not in ALLOWED_TYPES:[m
         raise HTTPException([m
             status_code=400,[m
             detail="Only PDF, PNG and JPEG files are allowed."[m
         )[m
 [m
[31m-    content = await file.read(MAX_FILE_SIZE + 1)[m
[31m-[m
     if len(content) > MAX_FILE_SIZE:[m
         raise HTTPException([m
             status_code=413,[m
[36m@@ -33,7 +35,8 @@[m [masync def upload_certificate(file: UploadFile = File(...)):[m
             status_code=400,[m
             detail="Uploaded file is empty."[m
         )[m
[31m-    file_extension = ALLOWED_TYPES[file.content_type][m
[32m+[m
[32m+[m[32m    file_extension = ALLOWED_TYPES[content_type][m
 [m
     if file_extension == ".pdf" and not content.startswith(b"%PDF-"):[m
         raise HTTPException([m
[36m@@ -51,11 +54,51 @@[m [masync def upload_certificate(file: UploadFile = File(...)):[m
         raise HTTPException([m
             status_code=400,[m
             detail="Invalid JPEG file signature."[m
[31m-        )    [m
[32m+[m[32m        )[m
[32m+[m
[32m+[m
[32m+[m[32m@router.post("/upload")[m
[32m+[m[32masync def upload_certificate(file: UploadFile = File(...)):[m
[32m+[m
[32m+[m[32m    content = await file.read(MAX_FILE_SIZE + 1)[m
[32m+[m
[32m+[m[32m    validate_file(content, file.content_type)[m
 [m
     return {[m
         "message": "Certificate received successfully",[m
         "filename": file.filename,[m
         "content_type": file.content_type,[m
         "size_bytes": len(content)[m
[31m-    }[m
\ No newline at end of file[m
[32m+[m[32m    }[m
[32m+[m
[32m+[m
[32m+[m[32m@router.post("/ocr")[m
[32m+[m[32masync def process_certificate(file: UploadFile = File(...)):[m
[32m+[m
[32m+[m[32m    content = await file.read(MAX_FILE_SIZE + 1)[m
[32m+[m
[32m+[m[32m    validate_file(content, file.content_type)[m
[32m+[m
[32m+[m[32m    try:[m
[32m+[m[32m        ocr_pages = extract_text(content, file.content_type)[m
[32m+[m
[32m+[m[32m        extracted_fields = extract_certificate_fields(ocr_pages)[m
[32m+[m
[32m+[m[32m    except ValueError as error:[m
[32m+[m[32m        raise HTTPException([m
[32m+[m[32m            status_code=400,[m
[32m+[m[32m            detail=str(error)[m
[32m+[m[32m        )[m
[32m+[m
[32m+[m[32m    except Exception:[m
[32m+[m[32m        raise HTTPException([m
[32m+[m[32m            status_code=500,[m
[32m+[m[32m            detail="An error occurred while processing the certificate."[m
[32m+[m[32m        )[m
[32m+[m
[32m+[m[32m    return {[m
[32m+[m[32m        "message": "OCR and field extraction completed",[m
[32m+[m[32m        "filename": file.filename,[m
[32m+[m[32m        "pages": ocr_pages,[m
[32m+[m[32m        "extracted_fields": extracted_fields[m
[32m+[m[32m    }[m
