"""Add-on: the override log.

OFF by default (settings.yaml features.override_log). When on:
- each pending escalation is saved to memory, so a later answer can be matched to it;
- a human answer arrives as an event of kind HUMAN_DECISION_KIND with payload
  {"escalation_id", "choice", "why"}; when the choice differs from the desk's, a small
  OverrideRecord is saved to memory (what the desk decided, what the human chose, one line why);
- replay/bench.py can rerun the ticks and compare the desk's new decision with the human's choice.
When off, nothing here runs and the core path is unchanged.
"""
from __future__ import annotations

from ..memory.node import recall, remember, search
from ..schemas import Escalation, OverrideRecord, RawEvent
from ..state import DeskContext

HUMAN_DECISION_KIND = "human_decision"   # add-on only: the event kind a person's answer arrives as


def save_pending(escalations: list[Escalation], ctx: DeskContext) -> None:
    for e in escalations:
        remember(ctx, "escalations", e.escalation_id, e.model_dump())


def record_answers(events: list[RawEvent], tick_id: str, ctx: DeskContext) -> list[OverrideRecord]:
    out = []
    for ev in events:
        if ev.kind != HUMAN_DECISION_KIND:
            continue
        esc_id = str(ev.payload.get("escalation_id", ""))
        pending = recall(ctx, "escalations", esc_id)
        if pending is None:
            continue
        choice = str(ev.payload.get("choice", ""))
        if choice and choice != pending["action"]:
            rec = OverrideRecord(escalation_id=esc_id, subject_id=pending["subject_id"], tick_id=tick_id,
                                 desk_decision=pending["action"], human_choice=choice,
                                 why=str(ev.payload.get("why", ""))[:200])
            remember(ctx, "overrides", esc_id, rec.model_dump())
            out.append(rec)
    return out


def all_overrides(ctx: DeskContext) -> list[OverrideRecord]:
    return [OverrideRecord(**v) for v in search(ctx, "overrides", limit=1000)]
