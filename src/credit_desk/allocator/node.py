"""Allocator.

Turns judgments into concrete actions (with amounts where money moves) and orders them.

STUB: one allocation per judgment, action = decision, no amount, ordered by confidence.
TODO: budget split and amounts from the Week 4 brief.
"""
from __future__ import annotations

from ..schemas import Allocation
from ..state import DeskContext, DeskState


def node(state: DeskState, ctx: DeskContext) -> dict:
    js = sorted(state.get("judgments", []), key=lambda j: (-j.confidence, j.subject_id))
    out = [Allocation(subject_id=j.subject_id, action=j.decision, judgment_id=j.judgment_id, priority=i)
           for i, j in enumerate(js)]
    return {"allocations": out}
