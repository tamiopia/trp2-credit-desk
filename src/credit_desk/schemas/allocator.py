from __future__ import annotations

from pydantic import BaseModel


class Allocation(BaseModel):
    subject_id: str
    action: str                 # "set_limit"
    judgment_id: str
    amount: float | None = None     # the new limit
    old_limit: float | None = None
    drawn: float | None = None
    priority: int = 0
    note: str = ""
