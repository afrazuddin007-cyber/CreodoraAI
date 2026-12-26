from fastapi import FastAPI

app = FastAPI(
    title="CredShield AI API",
    description="Academic Credential Verification Platform",
    version="1.0.0"
)

@app.get("/")
def home():
    return {"message": "CredShield AI Backend is running"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}