from __future__ import annotations

from pydantic import BaseModel, Field


class GuardVerdict(BaseModel):
    subject_id: str
    action: str
    judgment_id: str
    allowed: bool
    needs_human: bool = False
    amount: float | None = None          # the limit after the guard (may be corrected)
    proposed: float | None = None        # what reached the guard
    corrected: bool = False
    rule_ids: list[str] = Field(default_factory=list)
    reason: str = ""
