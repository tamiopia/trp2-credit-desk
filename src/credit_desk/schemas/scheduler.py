from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ScheduledAction(BaseModel):
    action_id: str
    subject_id: str
    action: str                 # set_limit | ask_security | send_officer | file_outlook
    run_at_tick: str
    idempotency_key: str
    amount: float | None = None
    harsh: bool = False         # counts towards the harsh steps of the four-week window
    reason: str = ""
    args: dict[str, Any] = Field(default_factory=dict)
    sent: bool = False
    result: Any = None
    error: str | None = None
