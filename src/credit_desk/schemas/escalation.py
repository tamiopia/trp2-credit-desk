from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class Escalation(BaseModel):
    escalation_id: str
    subject_id: str
    action: str
    judgment_id: str
    reason: str = ""
    status: Literal["pending", "approved", "rejected", "overridden"] = "pending"
    human_choice: str | None = None
    human_reason: str | None = None


class OverrideRecord(BaseModel):
    """Add-on: an officer overrode the desk. What the desk decided, what the human chose, and why."""

    escalation_id: str
    subject_id: str
    tick_id: str
    desk_decision: str
    human_choice: str
    why: str = ""
