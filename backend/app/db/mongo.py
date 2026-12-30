import logging
from functools import lru_cache

from pymongo import ASCENDING, MongoClient
from pymongo.database import Database

from app.core.config import settings


logger = logging.getLogger(__name__)


@lru_cache
def get_client() -> MongoClient:
    return MongoClient(
        settings.MONGODB_URL,
        serverSelectionTimeoutMS=3000,
    )


def get_db() -> Database:
    """FastAPI dependency: the application database."""

    return get_client()[settings.MONGODB_DB]


def ensure_indexes(db: Database) -> None:
    """Create the indexes the application depends on."""

    db.certificates.create_index(
        [("public_id", ASCENDING)], unique=True
    )
    db.certificates.create_index(
        [("file_sha256", ASCENDING)], unique=True
    )
    db.certificates.create_index(
        [("issuer_name", ASCENDING), ("certificate_number", ASCENDING)]
    )
    db.certificates.create_index(
        [("holder_name_normalized", ASCENDING)]
    )
    db.verifications.create_index(
        [("verification_id", ASCENDING)], unique=True
    )
