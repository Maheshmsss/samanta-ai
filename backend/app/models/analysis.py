"""
Database models.

Privacy note: we intentionally store only what is needed to display a report.
We do not store any personal data about end users of the audited service.
Extracted document text is stored only so a report can be regenerated during
the prototype demo; in a production deployment this should be time-limited
or disabled entirely (see docs/responsible_ai.md).
"""
import uuid
from datetime import datetime

from sqlalchemy import Column, String, Integer, Float, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from app.database import Base


def generate_id() -> str:
    return str(uuid.uuid4())


class Analysis(Base):
    __tablename__ = "analyses"

    id = Column(String, primary_key=True, default=generate_id)
    filename = Column(String, nullable=True)
    input_type = Column(String, nullable=False)  # "pdf" or "text"
    extracted_text = Column(Text, nullable=False)
    score = Column(Integer, nullable=False)
    summary = Column(Text, nullable=True)
    overall_reasoning = Column(Text, nullable=True)
    confidence = Column(Float, nullable=True)
    ai_mode = Column(String, nullable=False, default="mock")  # "mock" or "llm"
    # Stored as JSON strings (kept simple - no separate tables needed for these lists)
    missing_information_json = Column(Text, nullable=True, default="[]")
    simplification_suggestions_json = Column(Text, nullable=True, default="[]")
    created_at = Column(DateTime, default=datetime.utcnow)

    barriers = relationship("Barrier", back_populates="analysis", cascade="all, delete-orphan")


class Barrier(Base):
    __tablename__ = "barriers"

    id = Column(String, primary_key=True, default=generate_id)
    analysis_id = Column(String, ForeignKey("analyses.id"), nullable=False)
    category = Column(String, nullable=False)
    severity = Column(String, nullable=False)  # low / medium / high
    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    evidence = Column(Text, nullable=True)
    recommendation = Column(Text, nullable=True)

    analysis = relationship("Analysis", back_populates="barriers")


class Guideline(Base):
    __tablename__ = "guidelines"

    id = Column(String, primary_key=True, default=generate_id)
    category = Column(String, nullable=False)
    title = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    source = Column(String, nullable=True)
