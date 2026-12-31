"""
Database models.

Privacy note: we store only what is needed to display a report for its short
retention window. Report access is protected by a high-entropy capability token
whose SHA-256 hash is stored here; the plaintext token is returned once at
analysis creation time and never persisted.
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


def generate_id() -> str:
    return str(uuid.uuid4())


def utcnow() -> datetime:
    """Naive UTC timestamp (SQLite stores naive datetimes consistently)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Analysis(Base):
    __tablename__ = "analyses"

    id = Column(String, primary_key=True, default=generate_id)
    filename = Column(String, nullable=True)
    input_type = Column(String, nullable=False)  # "pdf" or "text"
    extracted_text = Column(Text, nullable=False)
    score = Column(Integer, nullable=True)
    summary = Column(Text, nullable=True)
    overall_reasoning = Column(Text, nullable=True)
    confidence = Column(Float, nullable=True)
    # Actual provider used ("deterministic", "groq", "legacy_llm") for compatibility.
    ai_mode = Column(String, nullable=False, default="deterministic")
    missing_information_json = Column(Text, nullable=True, default="[]")
    simplification_suggestions_json = Column(Text, nullable=True, default="[]")
    created_at = Column(DateTime, default=utcnow)

    # Provenance
    requested_provider = Column(String, nullable=True, default="deterministic")
    actual_provider = Column(String, nullable=True, default="deterministic")
    model_name = Column(String, nullable=True)
    fallback_flag = Column(Boolean, nullable=False, default=False)
    fallback_reason = Column(String, nullable=True)
    analysis_status = Column(String, nullable=False, default="completed")
    provider_latency_ms = Column(Integer, nullable=True)
    token_usage_json = Column(Text, nullable=True, default="{}")

    # Coverage / assessment
    coverage_percent = Column(Float, nullable=True, default=0.0)
    assessed_checks = Column(Integer, nullable=False, default=0)
    total_checks = Column(Integer, nullable=False, default=12)
    checks_json = Column(Text, nullable=True, default="[]")

    # Access and retention
    capability_token_hash = Column(String, nullable=True, index=True)
    expires_at = Column(DateTime, nullable=True, index=True)

    barriers = relationship(
        "Barrier", back_populates="analysis", cascade="all, delete-orphan"
    )


class Barrier(Base):
    __tablename__ = "barriers"

    id = Column(String, primary_key=True, default=generate_id)
    analysis_id = Column(String, ForeignKey("analyses.id"), nullable=False)
    finding_id = Column(String, nullable=True)
    check_id = Column(String, nullable=True)
    category = Column(String, nullable=False)
    severity = Column(String, nullable=False)  # low / medium / high
    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    evidence = Column(Text, nullable=True)
    recommendation = Column(Text, nullable=True)
    location = Column(String, nullable=True)
    detection_method = Column(String, nullable=True)
    evidence_strength = Column(String, nullable=True)
    assessment_status = Column(String, nullable=False, default="inferred")
    guideline_references_json = Column(Text, nullable=True, default="[]")

    analysis = relationship("Analysis", back_populates="barriers")


class Guideline(Base):
    __tablename__ = "guidelines"

    id = Column(String, primary_key=True, default=generate_id)
    key = Column(String, nullable=True, unique=True)
    category = Column(String, nullable=False)
    title = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    source = Column(String, nullable=True)
    version = Column(Integer, nullable=False, default=1)
    guidance_type = Column(String, nullable=False, default="samanta_guidance")
