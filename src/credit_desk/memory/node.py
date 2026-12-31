"""Memory: remember, recall, search, forget over the LangGraph store.

These four wrap BaseStore.put/get/search/delete so parts never touch the store directly. Keys live
under (settings.memory.namespace, kind). The graph node at the end of each tick saves the ledger.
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
    for entry in state.get("ledger", []):
        if not entry.duplicate:
            remember(ctx, "ledger", entry.event_id, entry.model_dump())
    return {}
