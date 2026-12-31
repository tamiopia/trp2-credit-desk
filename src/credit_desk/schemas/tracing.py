from __future__ import annotations

from pydantic import BaseModel


class CallCost(BaseModel):
    part: str
    model: str
    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float = 0.0
