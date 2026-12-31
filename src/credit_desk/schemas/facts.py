from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class Fact(BaseModel):
    """One field about one subject, always tied to the records it came from."""

    fact_id: str
    subject_id: str
    field: str
    value: Any = None
    record_ids: list[str] = Field(default_factory=list)
    source: Literal["record", "notes_reader"] = "record"


class NoteReading(BaseModel):
    """What the notes reader took from one officer visit note: fixed fields and record ids only."""

    note_id: str
    subject_id: str
    fields: dict[str, Any] = Field(default_factory=dict)
    record_ids: list[str] = Field(default_factory=list)
