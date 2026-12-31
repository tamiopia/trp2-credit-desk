from __future__ import annotations

from pydantic import BaseModel, Field


class ZombieFlag(BaseModel):
    subject_id: str
    reason: str
    record_ids: list[str] = Field(default_factory=list)
    last_activity_tick: str | None = None
