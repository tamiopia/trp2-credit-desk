"""Scheduler.

Turns allowed, non-escalated verdicts into scheduled actions, each with an idempotency key so the
same action is never sent twice, even across a restart (keys are kept in memory).
"""
from __future__ import annotations

import hashlib

from ..memory.node import recall, remember
from ..schemas import ScheduledAction
from ..state import DeskContext, DeskState


def idempotency_key(tick_id: str, subject_id: str, action: str, judgment_id: str) -> str:
    return hashlib.sha256(f"{tick_id}|{subject_id}|{action}|{judgment_id}".encode()).hexdigest()[:24]


def node(state: DeskState, ctx: DeskContext) -> dict:
    tick_id = state["tick"].tick_id
    escalated = {(e.subject_id, e.action) for e in state.get("escalations", [])}
    amounts = {(a.subject_id, a.action): a.amount for a in state.get("allocations", [])}
    out = []
    for v in state.get("verdicts", []):
        if not v.allowed or v.needs_human or (v.subject_id, v.action) in escalated:
            continue
        key = idempotency_key(tick_id, v.subject_id, v.action, v.judgment_id)
        if recall(ctx, "scheduled", key) is not None:
            continue
        act = ScheduledAction(action_id=key, subject_id=v.subject_id, action=v.action,
                              run_at_tick=tick_id,  # TODO: later ticks from settings.tick.length
                              idempotency_key=key, amount=amounts.get((v.subject_id, v.action)))
        remember(ctx, "scheduled", key, act.model_dump())
        out.append(act)
    return {"scheduled": out}
