"""Escalation (human hand-off), right after the guard.

A move that is large or unclear is not sent: it is held at the safe value (the old limit, so no
new money goes out and nobody is cut harshly) and written down for a person. Triggers come from
config/escalation.yaml. Held moves are never sent later by themselves (Week 3 MW-17: no action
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
    cfg = ctx.escalation or {}
    big = float(cfg.get("raise_over_pct", 20.0))
    min_conf = float(cfg.get("min_confidence_for_raise", 0.5))
    week = state.get("week", 0)
    js = {j.subject_id: j for j in state.get("judgments", [])}
    allocs = {a.subject_id: a for a in state.get("allocations", [])}
    out = []
    for v in state.get("verdicts", []):
        a, j = allocs.get(v.subject_id), js.get(v.subject_id)
        old = (a.old_limit or 0.0) if a else 0.0
        amount = v.amount or 0.0
        why = []
        if v.needs_human:
            why.append(v.reason or "guard asked for a person")
        if old > 0 and amount > old * (1 + big / 100.0):
            why.append(f"raise of {(amount / old - 1) * 100:.0f}% is over {big:.0f}%")
        if j and amount > old and j.confidence < min_conf:
            why.append(f"raise with judge confidence {j.confidence:.2f} < {min_conf}")
        if j and amount > old and j.source == "fallback":
            why.append("raise without a model judgement")
        if why:
            out.append(Escalation(escalation_id=f"w{week}:{v.subject_id}:{v.action}", subject_id=v.subject_id,
                                  action=v.action, judgment_id=v.judgment_id, reason="; ".join(why)))
    result: dict[str, Any] = {"escalations": out}
    if feature(ctx.settings, "override_log"):
        override_log.save_pending(out, ctx)
        result["overrides"] = override_log.record_answers(state.get("events", []), str(week), ctx)
    if ctx.runlog:
        ctx.runlog.write_week(week, "escalation.json", [e.model_dump() for e in out])
    return result
