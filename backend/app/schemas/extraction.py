
from typing import Any, Literal

from pydantic import BaseModel, Field


ExtractionStatus = Literal[
    "extracted",
    "needs_review",
    "not_found"
]


class FieldEvidence(BaseModel):
    text: str
    page: int = 1
    confidence: float = Field(ge=0.0, le=1.0)


class DetailedField(BaseModel):
    value: Any | None = None
    original_text: str | None = None
    status: ExtractionStatus = "not_found"
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    evidence: list[FieldEvidence] = Field(default_factory=list)


class DetailedExtraction(BaseModel):
    certificate_category: str = "unknown"
    fields: dict[str, DetailedField] = Field(default_factory=dict)
    review_required: list[str] = Field(default_factory=list)
