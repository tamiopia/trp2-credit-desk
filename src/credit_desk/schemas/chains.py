from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ChainLink(BaseModel):
    """One tie between two borrowers on the desk, or a borrower and an outside payer."""

    subject_id: str
    other: str                              # another borrower id, or an outside party's name
    kind: Literal["owner", "trade", "payer"] = "trade"
    record_ids: list[str] = Field(default_factory=list)


class Group(BaseModel):
    """Borrowers with the same owners: the central bank's cap counts them together."""

    group_id: str
    members: list[str]
    record_ids: list[str] = Field(default_factory=list)
