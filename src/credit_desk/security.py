"""When the desk asks a borrower for security, all worked out in code except one answer from the judge.

Asking goes on the public register: customers and suppliers of the borrower hold back for some weeks.
So a warning sign alone is never a reason. All of these must hold, and anything unknown counts as no:
  1. the loan can't be repaid from the business: the judge says so citing records, and the forecast agrees
  2. there is time: it can't stop trading, or be valued, before the registration counts
  3. it is within the harsh steps that cost the desk no funds (the scheduler counts those)
  4. what it adds to the money recovered is more than the sales the borrower would lose
  5. the borrower doesn't regularly pay another borrower on our book that still trades
One with a plain failing sign (signs.py) gets no new money and is not expected to live, as in the closed file where
stock was registered at once and the most was recovered: for it only 2, 3 and 5 count.
The figures come from the run's handbook and closed files (rules.py). There are no fallbacks for them.
"""
from __future__ import annotations

from typing import Any

from .facts.statement import weekly
from .memory.node import recall
from .risk import closed
from .signs import kind
from .state import DeskContext, DeskState


def secured(row: Any) -> bool:
    return bool(row and "regist" in (row.security or "").lower())


def buys_from(bid: str, state: DeskState, weeks: int) -> list[str]:
    """Borrowers still trading that this one paid in more than one of its last weeks."""
    names = {(b.name or "").strip().lower(): b.borrower_id for b in state["desk"].borrowers if b.name and not closed(b)}
    week, seen = state.get("week", 0), {}
    for line in weekly(((state.get("records") or {}).get(bid) or {}).get("statement"))[0]:
        if line["week"] < week - weeks:
            continue
        for who in line.get("who") or {}:
            way, _, name = who.partition(": ")
            other = names.get(name.strip().lower()) if way == "out" else None
            if other and other != bid:
                seen.setdefault(other, set()).add(line["week"])
    return sorted(o for o, ws in seen.items() if len(ws) > 1)


def reasons_against(bid: str, state: DeskState, ctx: DeskContext) -> list[str]:
    """Why security isn't asked of this borrower this week; empty when all conditions hold."""
    row, week = state["desk"].row(bid), state.get("week", 0)
    j = next((x for x in state.get("judgments", []) if x.subject_id == bid), None)
    sig = next((s for s in state.get("signals", []) if s.subject_id == bid), None)
    if closed(row) or secured(row) or recall(ctx, "security", bid):
        return ["closed, or already registered or asked"]
    al, q, says = (ctx.policy.get(k) or {} for k in ("allocation", "quarter", "security"))
    no, lost = [], kind(ctx, bid) == "failing"
    if not lost and (not j or j.source != "model" or j.can_repay != "no" or not j.cited_record_ids):
        no.append("the judge doesn't say the loan can't be repaid from the business")
    path = sig.need_path if sig else []
    first = (recall(ctx, "first_limit", bid) or {}).get("limit") or 0.0
    if not lost and (not path or min(path) < (row.drawn or 0.0) + (row.waiting or 0.0) or path[-1] <= max(first, row.limit or 0.0)):
        no.append("the forecast doesn't show a loan that only grows past its limit")
    lead, gain, fall, weeks = (says.get(k) for k in ("lead_weeks", "gain_pct", "sales_fall_pct", "sales_fall_weeks"))
    left = min(int(al.get("stops_after_weeks_over", 5)) - (row.weeks_over or 0) - 1,
               int(q.get("weeks", 13)) + int(q.get("weeks_after", 13)) - week)
    if lead is None or left < lead:
        no.append("how early it must be registered isn't stated" if lead is None else f"it could stop in {left} weeks, before a registration counts")
    if lost:
        no += [] if gain else ["the gain isn't known"]
    elif None in (gain, fall, weeks) or not sig or sig.inflow_recent is None:
        no.append("the gain or the harm isn't known")
    elif (row.drawn or 0.0) * gain <= sig.inflow_recent * fall * weeks:
        no.append(f"it would recover {(row.drawn or 0.0) * gain / 100:.0f} more and cost {sig.inflow_recent * fall * weeks / 100:.0f} of sales")
    hit = buys_from(bid, state, int(al.get("trend_weeks", 4)))
    if hit:
        no.append(f"it regularly pays {', '.join(hit)}, still trading on our book")
    return no
