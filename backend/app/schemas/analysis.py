"""
Pydantic schemas.

These define:
  1. The structured JSON contract produced by AI providers and validated before
     it can influence an assessment.
  2. The API request/response shapes returned to the frontend.

Provider provenance, assessment coverage, and finding metadata are first-class
fields so deterministic fallback can never be mistaken for a live model result.
"""
from datetime import datetime, timezone
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field, field_serializer, field_validator


def _iso_utc(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


class Severity(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class BarrierCategory(str, Enum):
    language_accessibility = "language_accessibility"
    readability = "readability"
    instruction_clarity = "instruction_clarity"
    visual_document_accessibility = "visual_document_accessibility"
    digital_accessibility = "digital_accessibility"
    information_completeness = "information_completeness"


class AssessmentStatus(str, Enum):
    """How strongly a finding or check is supported by evidence."""

    observed = "observed"
    inferred = "inferred"
    not_assessed = "not_assessed"
    unable_to_determine = "unable_to_determine"


class EvidenceStrength(str, Enum):
    strong = "strong"
    moderate = "moderate"
    weak = "weak"


class CheckOutcome(str, Enum):
    barrier = "barrier"
    pass_ = "pass"
    unavailable = "unavailable"


class BarrierFinding(BaseModel):
    """One accessibility barrier finding, produced by deterministic checks
    and/or an LLM provider and enriched with provenance metadata."""

    category: BarrierCategory
    severity: Severity
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1)
    evidence: Optional[str] = Field(
        default=None,
        description="A short quote or excerpt from the document supporting this finding.",
    )
    recommendation: Optional[str] = Field(default=None)

    # Phase 1/3 metadata (assigned by Samanta AI, never trusted from an LLM)
    finding_id: Optional[str] = None
    check_id: Optional[str] = None
    location: Optional[str] = None
    detection_method: Optional[str] = None
    evidence_strength: Optional[EvidenceStrength] = None
    assessment_status: AssessmentStatus = AssessmentStatus.inferred
    guideline_references: List[str] = Field(default_factory=list)


class SimplificationSuggestion(BaseModel):
    original: str
    simplified: str


class AIAnalysisOutput(BaseModel):
    """Validated analysis payload shared by all providers."""

    document_summary: str = Field(..., min_length=1)
    barriers: List[BarrierFinding] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)
    simplification_suggestions: List[SimplificationSuggestion] = Field(default_factory=list)
    overall_reasoning: str = Field(..., min_length=1)
    # Self-reported model confidence. Not used to calculate deductions or scores.
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)

    @field_validator("confidence")
    @classmethod
    def clamp_confidence(cls, v: Optional[float]) -> Optional[float]:
        if v is None:
            return None
        return max(0.0, min(1.0, v))


# ---------------------------------------------------------------------------
# API request / response models
# ---------------------------------------------------------------------------

class AnalyzeTextRequest(BaseModel):
    text: str = Field(..., min_length=1, description="Raw text of the document/notice to analyze.")


class GuidelineReference(BaseModel):
    key: str
    title: str
    category: str
    version: int = 1
    guidance_type: str = "samanta_guidance"
    source: Optional[str] = None


class BarrierResponse(BaseModel):
    finding_id: str
    check_id: Optional[str] = None
    category: str
    severity: str
    title: str
    description: str
    evidence: Optional[str] = None
    recommendation: Optional[str] = None
    location: Optional[str] = None
    detection_method: Optional[str] = None
    evidence_strength: Optional[str] = None
    assessment_status: str = "inferred"
    guideline_references: List[GuidelineReference] = Field(default_factory=list)


class CheckResultResponse(BaseModel):
    check_id: str
    category: str
    label: str
    status: str
    outcome: str
    detail: Optional[str] = None


class AnalysisResponse(BaseModel):
    analysis_id: str
    filename: Optional[str] = None
    input_type: str
    score: Optional[int] = None
    score_label: Optional[str] = None
    summary: Optional[str] = None
    overall_reasoning: Optional[str] = None
    confidence: Optional[float] = None
    ai_mode: str
    barriers: List[BarrierResponse]
    missing_information: List[str]
    simplification_suggestions: List[SimplificationSuggestion]
    extracted_text_preview: str
    created_at: datetime

    # Provenance
    requested_provider: str
    actual_provider: str
    model_name: Optional[str] = None
    fallback_flag: bool = False
    fallback_reason: Optional[str] = None
    analysis_status: str = "completed"
    provider_latency_ms: Optional[int] = None
    token_usage: Optional[dict] = None

    # Coverage / assessment
    coverage_percent: float = 0.0
    assessed_checks: int = 0
    total_checks: int = 12
    coverage_status: str = "limited"
    checks: List[CheckResultResponse] = Field(default_factory=list)

    # Capability token is returned ONLY on creation; never persisted in plaintext.
    capability_token: Optional[str] = None
    expires_at: Optional[datetime] = None

    model_config = {"from_attributes": True, "protected_namespaces": ()}

    @field_serializer("created_at", "expires_at")
    def serialize_dt(self, value: Optional[datetime]) -> Optional[str]:
        return _iso_utc(value) if value is not None else None


class DeleteResponse(BaseModel):
    deleted: bool
    analysis_id: str


class ImprovementRequest(BaseModel):
    finding_id: str = Field(..., min_length=1, max_length=100)


class ImprovementResponse(BaseModel):
    finding_id: str
    original_text: str
    improved_text: str
    changes: List[str]
    preserved_facts: List[str]
    fact_preservation_verified: bool
    requires_human_review: bool
    message: str


class HealthResponse(BaseModel):
    status: str
    ai_provider: str
    requested_provider: str
    demo_mode: bool


class ReadinessResponse(BaseModel):
    status: str
    database: str
    requested_provider: str
    provider_configured: bool
    model_name: Optional[str] = None

    model_config = {"protected_namespaces": ()}


class GuidelineResponse(BaseModel):
    id: str
    key: Optional[str] = None
    category: str
    title: str
    content: str
    source: Optional[str] = None
    version: int = 1
    guidance_type: str = "samanta_guidance"

    model_config = {"from_attributes": True}
