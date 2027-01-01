from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class Judgment(BaseModel):
    judgment_id: str
    subject_id: str
    decision: Literal["raise", "hold", "cut"] = "hold"
    proposed_limit: float | None = None
    can_repay: Literal["yes", "no", "unsure"] = "unsure"         # from the business itself; whether to ask for security is code's (security.py)
    outlook_pct: float = Field(default=10.0, ge=0.0, le=100.0)   # chance it stops trading before valuation
    visit_value: float = Field(default=0.0, ge=0.0, le=1.0)      # how much a visit could change the call
    rationale: str = ""
    cited_record_ids: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    source: Literal["model", "fallback"] = "model"
    borrower_explanation: str | None = None   # add-on, filled only when the switch is on
