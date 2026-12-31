from __future__ import annotations

from pydantic import BaseModel


class ScheduledAction(BaseModel):
    action_id: str
    subject_id: str
    action: str
    run_at_tick: str
    idempotency_key: str
    amount: float | None = None
