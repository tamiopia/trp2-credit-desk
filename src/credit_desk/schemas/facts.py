from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class Fact(BaseModel):
    """One field about one borrower, always tied to the record it came from."""

    fact_id: str
    subject_id: str
    field: str
    value: Any = None
    record_ids: list[str] = Field(default_factory=list)
    source: Literal["desk", "statement", "file", "officer", "notes_reader", "record"] = "record"
    week: int | None = None


class NoteReading(BaseModel):
    """What the notes reader took from one officer visit: fixed fields and record ids only."""

    note_id: str
    subject_id: str
    fields: dict[str, Any] = Field(default_factory=dict)
    record_ids: list[str] = Field(default_factory=list)


class Signals(BaseModel):
    """Numbers the code works out from one borrower's statement. The model never computes these."""

    subject_id: str
    weeks_seen: int = 0
    inflow_recent: float | None = None      # mean weekly inflow, last 4 weeks
    inflow_earlier: float | None = None     # mean weekly inflow, the 4 weeks before
    inflow_trend_pct: float | None = None   # recent vs earlier, in percent
    drawn_change: float | None = None       # drawn now minus drawn 4 weeks ago
    headroom: float | None = None           # limit minus drawn
    use_pct: float | None = None            # drawn as % of limit
    peak_drawn: float | None = None         # the most drawn in the last 8 weeks, today included
    need_path: list[float] = Field(default_factory=list)    # forecast need at the close of this week and the next ones
    record_ids: list[str] = Field(default_factory=list)
