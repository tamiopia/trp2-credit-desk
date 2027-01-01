from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class RawEvent(BaseModel):
    """One thing that arrived at the front door, as the run sent it (secrets removed)."""

    event_id: str
    kind: str
    source: str = ""
    subject_id: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


class TickInput(BaseModel):
    """One weekly tick. `week` comes from the tick when it carries one, else from the desk."""

    tick_id: str
    at: str = ""
    week: int | None = None
    final: bool = False                # the valuation tick, after the quarter closes
    events: list[RawEvent] = Field(default_factory=list)


class LedgerEntry(BaseModel):
    tick_id: str
    event_id: str
    kind: str
    duplicate: bool = False


class BorrowerRow(BaseModel):
    """One borrower as the desk shows it this week. Amounts in the desk's unit (thousand birr)."""

    borrower_id: str
    name: str = ""
    limit: float | None = None
    drawn: float | None = None
    status: str = ""                   # e.g. trading / stopped, when the desk says
    weeks_over: int = 0                # weeks running over its limit, when the desk says
    waiting: float = 0.0               # money its suppliers are waiting for
    security: str = ""                 # e.g. none / registered
    extra: dict[str, Any] = Field(default_factory=dict)


class DeskSnapshot(BaseModel):
    week: int | None = None
    funds: float | None = None
    capital: float | None = None       # the bank's capital, when the desk or handbook gives it
    borrower_cap: float | None = None  # the most for one borrower or group, when the desk gives the figure itself
    borrowers: list[BorrowerRow] = Field(default_factory=list)
    record_id: str = "desk"
    raw: Any = None

    def row(self, bid: str) -> BorrowerRow | None:
        return next((b for b in self.borrowers if b.borrower_id == bid), None)

    def in_use(self) -> float:
        return sum(max(b.limit or 0.0, b.drawn or 0.0) for b in self.borrowers)
