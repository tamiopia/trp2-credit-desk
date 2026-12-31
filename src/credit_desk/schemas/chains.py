from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ChainStep(BaseModel):
    step_id: str
    subject_id: str
    kind: str
    depends_on: list[str] = Field(default_factory=list)
    status: Literal["waiting", "ready", "done", "broken"] = "waiting"
