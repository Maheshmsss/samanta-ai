"""Capability-token generation, verification, expiry, and cleanup."""
import hashlib
import hmac
import logging
import secrets
from datetime import datetime, timedelta
from typing import Optional, Tuple

from app.config import get_settings
from app.models.analysis import Analysis, utcnow

logger = logging.getLogger("samanta.capability")


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def generate_capability_token() -> Tuple[str, str]:
    """Return (plaintext_token, sha256_hash). Plaintext is never stored."""
    token = secrets.token_urlsafe(32)
    return token, hash_token(token)


def expiry_from_now(hours: Optional[int] = None) -> datetime:
    settings = get_settings()
    ttl = settings.REPORT_TTL_HOURS if hours is None else hours
    return utcnow() + timedelta(hours=ttl)


def verify_capability(analysis: Analysis, token: Optional[str]) -> bool:
    """Constant-time verification of token hash + expiry."""
    if not token or not analysis.capability_token_hash:
        return False
    if analysis.expires_at is None or analysis.expires_at <= utcnow():
        return False
    candidate_hash = hash_token(token)
    return hmac.compare_digest(analysis.capability_token_hash, candidate_hash)


def is_expired(analysis: Analysis, now: Optional[datetime] = None) -> bool:
    current = now or utcnow()
    return analysis.expires_at is not None and analysis.expires_at <= current


def purge_expired_analyses(db, now: Optional[datetime] = None) -> int:
    """Delete expired reports and cascaded barriers/text. Returns deleted count."""
    current = now or utcnow()
    # Fetch and delete through ORM so cascade removes barriers.
    expired = (
        db.query(Analysis)
        .filter(Analysis.expires_at.isnot(None), Analysis.expires_at <= current)
        .all()
    )
    for analysis in expired:
        db.delete(analysis)
    if expired:
        db.commit()
        logger.info("Purged %s expired analysis report(s).", len(expired))
    return len(expired)
