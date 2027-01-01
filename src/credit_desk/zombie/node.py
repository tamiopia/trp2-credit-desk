"""Zombie detector (Caballero, Hoshi and Kashyap 2008, carried to one desk).

Flags a borrower whose money in is falling while what it owes rises, one that sits at its limit,
and one whose officer saw it closed or not trading. A borrower that
is short only because this desk just cut its limit gets no flag. Thresholds are in config/policy.yaml.
A flag carries the numbers and the records behind it; the judge decides what it means.
"""
from __future__ import annotations

from ..risk import squeezed
from ..schemas import ZombieFlag
from ..state import DeskContext, DeskState


def node(state: DeskState, ctx: DeskContext) -> dict:
    if state.get("skip"):
        return {}
    cfg = ctx.policy.get("zombie") or {}
    fall = float(cfg.get("inflow_fall_pct", -15))
    near = float(cfg.get("near_limit_pct", 95))
    desk = state.get("desk")
    ours = {b.borrower_id for b in desk.borrowers if squeezed(b, ctx)} if desk else set()
    week = state.get("week", 0)
    out = []
    for s in state.get("signals", []):
        if s.inflow_trend_pct is not None and s.inflow_trend_pct <= fall and (s.drawn_change or 0) > 0 and s.subject_id not in ours:
            out.append(ZombieFlag(subject_id=s.subject_id, record_ids=s.record_ids, last_activity_tick=str(week),
                                  reason=f"money in down {s.inflow_trend_pct}% over 4 weeks while drawn rose {s.drawn_change}"))
        if s.use_pct is not None and s.use_pct >= near and s.subject_id not in ours:
            out.append(ZombieFlag(subject_id=s.subject_id, record_ids=s.record_ids, last_activity_tick=str(week),
                                  reason=f"drawn is {s.use_pct}% of the limit"))
    for f in state.get("facts", []):
        if f.source == "notes_reader" and ((f.field == "closed" and f.value is True) or
                                           (f.field == "trading_normally" and f.value is False)):
            out.append(ZombieFlag(subject_id=f.subject_id, record_ids=f.record_ids, last_activity_tick=str(week),
                                  reason=f"officer: {f.field} = {f.value}"))
    if ctx.runlog:
        ctx.runlog.write_week(week, "zombie.json", [z.model_dump() for z in out])
    return {"zombies": out}
