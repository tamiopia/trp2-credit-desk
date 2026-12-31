from __future__ import annotations

from pydantic import BaseModel


class Allocation(BaseModel):
    subject_id: str
    action: str
    judgment_id: str
    amount: float | None = None
    priority: int = 0
