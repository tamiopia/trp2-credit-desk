"""How a borrower stands this week, worked out in code from the desk page and the judge's outlook.

One place for it, so the allocator, guard, scheduler and judge can't disagree about who is healthy.
  closed   stopped trading, or left the bank
  weak     over its limit, keeping suppliers waiting, or an outlook at or above risky_outlook_pct
  healthy  the rest, and one we squeezed: it is short only because the desk cut its limit
"""
from __future__ import annotations

from typing import Any

from .state import DeskContext

STOPPED_WORDS = ("stop", "closed", "default", "ceased", "insolv")
LEFT_WORDS = ("left", "moved", "repaid")


def stopped(row: Any) -> bool:
    return bool(row and any(w in (row.status or "").lower() for w in STOPPED_WORDS))


def left(row: Any) -> bool:
    return bool(row and not stopped(row) and any(w in (row.status or "").lower() for w in LEFT_WORDS))


def closed(row: Any) -> bool:
    return stopped(row) or left(row)


def squeezed(row: Any, ctx: DeskContext) -> float | None:
    """The limit a borrower had before we cut it, when that cut explains the pressure it is under:
    it was healthy then, the cut is recent, and all it needs now would have fitted the old limit."""
    from .memory.node import recall

    cut = recall(ctx, "cuts", row.borrower_id) if row and not closed(row) else None
    if not cut or cut.get("standing") != "healthy":
        return None
    weeks = int((ctx.policy.get("allocation") or {}).get("squeeze_weeks", 8))
    if (ctx.extras.get("week") or 0) - int(cut["week"]) > weeks or (row.limit or 0) >= cut["from"]:
        return None
    return float(cut["from"]) if (row.drawn or 0) + (row.waiting or 0) <= cut["from"] else None


def standing(row: Any, outlook: float, ctx: DeskContext) -> str:
    from .memory.node import recall

    if closed(row):
        return "closed"
    sign = (recall(ctx, "signs", row.borrower_id) or {}).get("kind")
    if sign:                                    # plain in the records (signs.py)
        return "weak" if sign == "failing" else "healthy"
    if squeezed(row, ctx):
        return "healthy"
    risky = float((ctx.policy.get("allocation") or {}).get("risky_outlook_pct", 35))
    if (row.weeks_over or 0) > 0 or (row.waiting or 0) > 0 or outlook >= risky:
        return "weak"
    return "healthy"


def harsh_left(ctx: DeskContext, week: int) -> int:
    """How many harsh steps (security, or a limit well under what is drawn) this week can still take."""
    from .memory.node import search

    cfg = ctx.policy.get("moves") or {}
    window = int(cfg.get("harsh_window_weeks", 4))
    used = sum(1 for h in search(ctx, "harsh", limit=1000) if week - window < int(h["week"]) <= week)
    return max(0, int(cfg.get("harsh_max", 2)) - used)


def riskiest_first(row: Any, outlook: float) -> tuple:
    """Sort key: weeks over the limit, then money owed to suppliers, then the outlook."""
    return (-(row.weeks_over or 0), -((row.waiting or 0) / max(row.limit or 1, 1)), -outlook)
