from fastapi import FastAPI
from app.api.certificates import router as certificates_router

app = FastAPI(
    title="CredShield AI API",
    description="Academic Credential Verification Platform",
    version="1.0.0"
)

app.include_router(certificates_router)


@app.get("/")
def home():
    return {"message": "CredShield AI Backend is running"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}