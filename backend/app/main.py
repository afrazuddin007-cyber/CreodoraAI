import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from app.api.certificates import router as certificates_router
from app.api.issuer import router as issuer_router
from app.api.verify import router as verify_router
from app.db.mongo import ensure_indexes, get_db

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        ensure_indexes(get_db())
    except Exception:
        logger.exception("Could not connect to MongoDB at startup")

    yield


app = FastAPI(
    lifespan=lifespan,
    title="CredShield AI API",
    description="Academic Credential Verification Platform",
    version="1.0.0"
)

app.include_router(certificates_router)
app.include_router(issuer_router)
app.include_router(verify_router)


@app.get("/")
def home():
    return {"message": "CredShield AI Backend is running"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}