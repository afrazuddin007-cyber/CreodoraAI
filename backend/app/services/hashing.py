import hashlib
import re


def sha256_hex(content: bytes) -> str:
    """SHA-256 of the exact uploaded bytes."""

    return hashlib.sha256(content).hexdigest()


def normalize_text(value: str | None) -> str | None:
    """Case-fold and collapse whitespace for matching.

    Characters are never "corrected": Iyer and lyer stay different.
    """

    if value is None:
        return None

    cleaned = re.sub(r"\s+", " ", value).strip().casefold()

    return cleaned or None
