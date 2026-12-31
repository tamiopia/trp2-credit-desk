from __future__ import annotations

from pydantic import BaseModel, Field


class Judgment(BaseModel):
    judgment_id: str
    subject_id: str
    decision: str
    rationale: str = ""
    cited_record_ids: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    borrower_explanation: str | None = None   # add-on, filled only when the switch is on
