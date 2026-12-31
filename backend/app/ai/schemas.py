"""Strict LLM output schema (all properties required, no extra properties).

This is separate from the API/finding schema so model output can never set
provenance, evidence strength, assessment status, or scoring metadata.
"""
from enum import Enum
from typing import List

from pydantic import BaseModel, ConfigDict, Field


class LLMSeverity(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class LLMBarrierCategory(str, Enum):
    language_accessibility = "language_accessibility"
    readability = "readability"
    instruction_clarity = "instruction_clarity"
    visual_document_accessibility = "visual_document_accessibility"
    digital_accessibility = "digital_accessibility"
    information_completeness = "information_completeness"


class LLMBarrierFinding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: LLMBarrierCategory
    severity: LLMSeverity
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1)
    evidence: str = Field(
        description="An exact short quote copied from the document. Barriers without a verifiable quote are discarded."
    )
    recommendation: str = Field(min_length=1)
    guideline_references: List[str] = Field(
        description="Guideline keys from the supplied guidance list that support this recommendation. Empty list if none apply."
    )


class LLMSimplificationSuggestion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    original: str = Field(min_length=1)
    simplified: str = Field(min_length=1)


class LLMAnalysisOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_summary: str = Field(min_length=1)
    barriers: List[LLMBarrierFinding]
    missing_information: List[str]
    simplification_suggestions: List[LLMSimplificationSuggestion]
    overall_reasoning: str = Field(min_length=1)
