"""Front door's graph step: the tick ledger.

A tick id seen before, or a week already worked, is a repeat: the ledger marks it and every later
part does nothing (the brief's "a tick arriving twice is worked once"). The ledger is in memory
(SQLite in a real run), so this holds across a restart.
"""
from __future__ import annotations

from ..memory.node import recall, remember
from ..schemas import LedgerEntry, TickInput
from ..state import DeskContext, DeskState


def node(state: DeskState, ctx: DeskContext) -> dict:
    tick: TickInput = state["tick"]
    seen_tick = recall(ctx, "ticks", tick.tick_id)
    seen_week = recall(ctx, "weeks", str(tick.week)) if tick.week is not None and not tick.final else None
    dup = bool(seen_tick and seen_tick.get("state") == "done") or bool(seen_week and seen_week.get("state") == "done")
    ledger = list(state.get("ledger", []))
    ledger.append(LedgerEntry(tick_id=tick.tick_id, event_id=tick.tick_id, kind="final" if tick.final else "tick", duplicate=dup))
    if not dup:
        remember(ctx, "ticks", tick.tick_id, {"state": "started", "week": tick.week})
    if ctx.runlog:
        ctx.runlog.step("intake", tick_id=tick.tick_id, week=tick.week, final=tick.final, duplicate=dup,
                        kind=tick.events[0].kind if tick.events else None)
    out: dict = {"ledger": ledger, "skip": dup, "events": list(tick.events)}
    if tick.week is not None:
        out["week"] = tick.week
    return out
