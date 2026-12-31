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
    db.users.create_index([("email", ASCENDING)], unique=True)
    db.users.create_index([("user_id", ASCENDING)], unique=True)
    db.audit_log.create_index([("created_at", ASCENDING)])
    db.reviews.create_index([("review_id", ASCENDING)], unique=True)
    db.reviews.create_index([("state", ASCENDING), ("created_at", ASCENDING)])
    db.reviews.create_index([("file_sha256", ASCENDING)])
    db.review_files.create_index([("review_id", ASCENDING)], unique=True)
    # Files of undecided reviews are deleted automatically after expiry.
    db.review_files.create_index([("expires_at", ASCENDING)], expireAfterSeconds=0)
    db.verifications.create_index(
        [("verification_id", ASCENDING)], unique=True
    )
