"""
Pydantic schemas.

These define:
  1. The strict structured JSON contract that the AI (mock or real LLM) must
     produce (AIAnalysisOutput). This is validated so a malformed LLM
     response can never crash the application.
  2. The API request/response shapes returned to the frontend.
"""
from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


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


class BarrierFinding(BaseModel):
    """One accessibility barrier finding, produced by AI analysis and/or
    deterministic checks."""

    category: BarrierCategory
    severity: Severity
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1)
    evidence: Optional[str] = Field(default=None, description="A short quote or excerpt from the document supporting this finding.")
    recommendation: Optional[str] = Field(default=None)


class SimplificationSuggestion(BaseModel):
    original: str
    simplified: str


class AIAnalysisOutput(BaseModel):
    """
    The exact structured JSON schema that both the mock AI service and the
    real LLM provider must return. Validated with Pydantic so that
    malformed LLM output is safely rejected rather than crashing the app.
    """

    document_summary: str = Field(..., min_length=1)
    barriers: List[BarrierFinding] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)
    simplification_suggestions: List[SimplificationSuggestion] = Field(default_factory=list)
    overall_reasoning: str = Field(..., min_length=1)
    confidence: float = Field(..., ge=0.0, le=1.0)

    @field_validator("confidence")
    @classmethod
    def clamp_confidence(cls, v: float) -> float:
        return max(0.0, min(1.0, v))


# ---------------------------------------------------------------------------
# API request / response models
# ---------------------------------------------------------------------------

class AnalyzeTextRequest(BaseModel):
    text: str = Field(..., min_length=1, description="Raw text of the document/notice to analyze.")


class BarrierResponse(BaseModel):
    category: str
    severity: str
    title: str
    description: str
    evidence: Optional[str] = None
    recommendation: Optional[str] = None

    model_config = {"from_attributes": True}


class AnalysisResponse(BaseModel):
    analysis_id: str
    filename: Optional[str] = None
    input_type: str
    score: int
    score_label: str
    summary: Optional[str] = None
    overall_reasoning: Optional[str] = None
    confidence: Optional[float] = None
    ai_mode: str
    barriers: List[BarrierResponse]
    missing_information: List[str]
    simplification_suggestions: List[SimplificationSuggestion]
    extracted_text_preview: str
    created_at: datetime

    model_config = {"from_attributes": True}


class HealthResponse(BaseModel):
    status: str
    ai_provider: str
    demo_mode: bool


class GuidelineResponse(BaseModel):
    id: str
    category: str
    title: str
    content: str
    source: Optional[str] = None

    model_config = {"from_attributes": True}
