"""Escalation (human hand-off), right after the guard.

Any verdict with needs_human becomes a pending escalation instead of an action. The scheduler
skips those. Extra triggers come from config/escalation.yaml (TODO, none written yet).

Add-on (OFF by default): the override log, see override_log.py.
"""
from __future__ import annotations

from typing import Any

from ..schemas import Escalation
from ..settings import feature
from ..state import DeskContext, DeskState
from . import override_log


def node(state: DeskState, ctx: DeskContext) -> dict:
    tick_id = state["tick"].tick_id
    escalations = [
        Escalation(escalation_id=f"{tick_id}:{v.subject_id}:{v.action}", subject_id=v.subject_id,
                   action=v.action, judgment_id=v.judgment_id, reason=v.reason or "guard asked for a person")
        for v in state.get("verdicts", []) if v.allowed and v.needs_human
    ]
    out: dict[str, Any] = {"escalations": escalations}
    if feature(ctx.settings, "override_log"):
        override_log.save_pending(escalations, ctx)
        out["overrides"] = override_log.record_answers(state.get("events", []), tick_id, ctx)
    return out
