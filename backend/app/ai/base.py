"""Shared provider result contract."""
from dataclasses import dataclass, field
from typing import Dict, Optional

from app.schemas.analysis import AIAnalysisOutput


@dataclass
class ProviderResult:
    output: AIAnalysisOutput
    actual_provider: str
    model_name: str
    latency_ms: int
    token_usage: Optional[Dict[str, int]] = None
    extra: Dict[str, object] = field(default_factory=dict)
