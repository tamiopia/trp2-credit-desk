"""Front door + tick ledger.

Takes the tick from the world, writes every event to the ledger, and marks duplicates (an event id
seen earlier in this tick, or in an earlier tick per memory). Only new events go on to the fact builder.
"""
from __future__ import annotations

from ..memory.node import recall
from ..schemas import LedgerEntry, TickInput
from ..state import DeskContext, DeskState


def node(state: DeskState, ctx: DeskContext) -> dict:
    tick: TickInput = state["tick"]
    seen: set[str] = set()
    ledger: list[LedgerEntry] = list(state.get("ledger", []))
    events = []
    for ev in tick.events:
        dup = ev.event_id in seen or recall(ctx, "ledger", ev.event_id) is not None
        seen.add(ev.event_id)
        ledger.append(LedgerEntry(tick_id=tick.tick_id, event_id=ev.event_id, kind=ev.kind, duplicate=dup))
        if not dup:
            events.append(ev)
    return {"ledger": ledger, "events": events}
