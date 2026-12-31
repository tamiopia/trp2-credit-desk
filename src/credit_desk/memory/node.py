"""Memory: remember, recall, search, forget over the LangGraph store.

These four wrap BaseStore.put/get/search/delete so parts never touch the store directly. Keys live
under (settings.memory.namespace, kind). In a real run the store is SQLite in the run's data
folder, so the ledger, idempotency keys and notes survive a restart.

The graph node at the end of each week writes one short note per borrower (the week, the limit
sent, the decision, the outlook and why), so next week's judge gets that note, not the history.
"""
from __future__ import annotations

from typing import Any

from ..state import DeskContext, DeskState


def _ns(ctx: DeskContext, kind: str) -> tuple[str, ...]:
    return (ctx.settings.get("memory", {}).get("namespace", "credit_desk"), kind)


def remember(ctx: DeskContext, kind: str, key: str, value: dict[str, Any]) -> None:
    ctx.store.put(_ns(ctx, kind), key, value)


def recall(ctx: DeskContext, kind: str, key: str) -> dict[str, Any] | None:
    item = ctx.store.get(_ns(ctx, kind), key)
    return None if item is None else item.value


def search(ctx: DeskContext, kind: str, filter: dict[str, Any] | None = None, limit: int = 100) -> list[dict[str, Any]]:
    return [i.value for i in ctx.store.search(_ns(ctx, kind), filter=filter, limit=limit)]


def forget(ctx: DeskContext, kind: str, key: str) -> None:
    ctx.store.delete(_ns(ctx, kind), key)


def node(state: DeskState, ctx: DeskContext) -> dict:
    tick = state["tick"]
    if state.get("skip"):
        return {}
    week = state.get("week", 0)
    sent = {a.subject_id: a for a in state.get("scheduled", []) if a.action == "set_limit"}
    flags: dict[str, list[str]] = {}
    for z in state.get("zombies", []):
        flags.setdefault(z.subject_id, []).append(z.reason)
    for j in state.get("judgments", []):
        a = sent.get(j.subject_id)
        remember(ctx, "notes", j.subject_id, {
            "week": week, "limit_sent": a.amount if a else None, "decision": j.decision,
            "outlook_pct": j.outlook_pct, "why": j.rationale[:240], "flags": flags.get(j.subject_id, [])[:3]})
    remember(ctx, "ticks", tick.tick_id, {"state": "done", "week": week})
    if not tick.final:
        remember(ctx, "weeks", str(week), {"state": "done", "tick_id": tick.tick_id})
    return {}
