import logging
from datetime import datetime, timezone
from typing import Any

from pymongo.database import Database


logger = logging.getLogger(__name__)


def log_event(
    db: Database,
    *,
    action: str,
    actor: dict[str, Any] | None = None,
    target: str | None = None,
    details: dict[str, Any] | None = None,
) -> None:
    """Append an audit entry. Never breaks the request if it fails."""

    try:
        db.audit_log.insert_one({
            "action": action,
            "actor": {
                "user_id": actor.get("user_id"),
                "email": actor.get("email"),
                "role": actor.get("role"),
            } if actor else None,
            "target": target,
            "details": details or {},
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
    except Exception:
        logger.exception("Could not write audit entry")
