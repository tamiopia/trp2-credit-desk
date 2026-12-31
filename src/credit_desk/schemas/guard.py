from __future__ import annotations

from pydantic import BaseModel, Field


class GuardVerdict(BaseModel):
    subject_id: str
    action: str
    judgment_id: str
    allowed: bool
    needs_human: bool = False
    rule_ids: list[str] = Field(default_factory=list)
    reason: str = ""
