"""Fact builder.

Turns new events into facts tied to record ids. Structured records map straight to facts in code.
Officer visit notes go through the small notes reader (notes_reader.py) for fixed fields only.
"""
from __future__ import annotations

from ..schemas import Fact
from ..state import DeskContext, DeskState
from .notes_reader import read_note

# TODO: set the event kinds from the world's data. These are placeholders.
NOTE_KINDS = {"visit_note"}


def node(state: DeskState, ctx: DeskContext) -> dict:
    facts: list[Fact] = []
    notes = []
    costs = []
    for ev in state.get("events", []):
        if ev.kind in NOTE_KINDS:
            reading, cost = read_note(ev, ctx)
            notes.append(reading)
            if cost:
                costs.append(cost)
            for name, value in reading.fields.items():
                facts.append(Fact(fact_id=f"{ev.event_id}:{name}", subject_id=reading.subject_id, field=name,
                                  value=value, record_ids=reading.record_ids or [ev.event_id], source="notes_reader"))
            continue
        # TODO: map the world's record shapes. For now, a payload "fields" dict becomes one fact per field.
        for name, value in (ev.payload.get("fields") or {}).items():
            facts.append(Fact(fact_id=f"{ev.event_id}:{name}", subject_id=ev.subject_id or "", field=name,
                              value=value, record_ids=[ev.event_id]))
    out = {"facts": facts, "notes": notes}
    if costs:
        out["costs"] = costs
    return out
