from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class RawEvent(BaseModel):
    """One thing that arrived at the front door (a record, a message, a payment, a note)."""

    event_id: str
    kind: str
    source: str = ""
    subject_id: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


class TickInput(BaseModel):
    tick_id: str
    at: str = ""                       # world time as the world gives it
    events: list[RawEvent] = Field(default_factory=list)


class LedgerEntry(BaseModel):
    tick_id: str
    event_id: str
    kind: str
    duplicate: bool = False
