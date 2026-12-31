from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class Discrepancy(BaseModel):
    """Records that disagree about one figure, and how the desk settled it."""

    discrepancy_id: str
    subject_id: str
    field: str
    values: list[Any] = Field(default_factory=list)
    record_ids: list[str] = Field(default_factory=list)
    status: Literal["open", "resolved"] = "open"
    settled_value: Any = None
    trusted_record: str | None = None
    reason: str = ""
