"""Escalation (human hand-off), right after the guard.

A move the guard marks for a person (needs_human) is not sent: it is held at the safe value (the old limit, so no
new money goes out and nobody is cut harshly) and written down for a person. No check marks one
at the moment, so nothing is held. Held moves are never sent later by themselves (Week 3 MW-17: no action
after a refused approval).

Add-on (OFF by default): the override log, see override_log.py.
"""
from __future__ import annotations

from typing import Any

from ..schemas import Escalation
from ..settings import feature
from ..state import DeskContext, DeskState
from . import override_log


def node(state: DeskState, ctx: DeskContext) -> dict:
    if state.get("skip"):
        return {"escalations": []}
    week = state.get("week", 0)
    out = []
    for v in state.get("verdicts", []):
        if v.needs_human:
            out.append(Escalation(escalation_id=f"w{week}:{v.subject_id}:{v.action}", subject_id=v.subject_id,
                                  action=v.action, judgment_id=v.judgment_id, reason=v.reason or "guard asked for a person"))
    result: dict[str, Any] = {"escalations": out}
    if feature(ctx.settings, "override_log"):
        override_log.save_pending(out, ctx)
        result["overrides"] = override_log.record_answers(state.get("events", []), str(week), ctx)
    if ctx.runlog:
        ctx.runlog.write_week(week, "escalation.json", [e.model_dump() for e in out])
    return result
