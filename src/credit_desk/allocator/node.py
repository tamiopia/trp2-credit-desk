"""Allocator: fits the judge's proposals into the desk's funds.

Funds in use for a borrower are its limit, or its drawn amount where that is higher. When the
proposals don't fit, raises are cut back first, starting with the borrowers least likely to keep
trading (expected value per birr = 1 - outlook); then unused headroom of those same borrowers is
freed down to what they have drawn. Nobody is cut below what they have drawn here.
"""
from __future__ import annotations

from ..schemas import Allocation
from ..state import DeskContext, DeskState


def node(state: DeskState, ctx: DeskContext) -> dict:
    if state.get("skip") or not state.get("desk"):
        return {"allocations": []}
    desk = state["desk"]
    reserve = float((ctx.policy.get("funds") or {}).get("reserve_pct", 2.0)) / 100.0
    funds = desk.funds if desk.funds is not None else desk.in_use()
    budget = funds * (1.0 - reserve)
    js = {j.subject_id: j for j in state.get("judgments", [])}
    plan: dict[str, float] = {}
    for b in desk.borrowers:
        j = js.get(b.borrower_id)
        old = b.limit or 0.0
        plan[b.borrower_id] = j.proposed_limit if j and j.proposed_limit is not None else old

    def drawn(bid: str) -> float:
        r = desk.row(bid)
        return (r.drawn or 0.0) if r else 0.0

    def old(bid: str) -> float:
        r = desk.row(bid)
        return (r.limit or 0.0) if r else 0.0

    def total() -> float:
        return sum(max(v, drawn(b)) for b, v in plan.items())

    value = {b: 1.0 - (js[b].outlook_pct / 100.0 if b in js else 0.5) for b in plan}
    order = sorted(plan, key=lambda b: value[b])            # least valuable first
    notes: dict[str, str] = {}
    for b in order:                                         # 1. cut raises back
        over = total() - budget
        if over <= 0:
            break
        extra = plan[b] - max(old(b), drawn(b))
        if extra > 0:
            cut = min(extra, over)
            plan[b] -= cut
            notes[b] = f"raise cut by {cut:.0f} to fit funds"
    for b in order:                                         # 2. free headroom down to drawn
        over = total() - budget
        if over <= 0:
            break
        head = plan[b] - drawn(b)
        if head > 0:
            cut = min(head, over)
            plan[b] -= cut
            notes[b] = (notes.get(b, "") + f"; headroom cut by {cut:.0f} to fit funds").strip("; ")
    ranked = sorted(plan, key=lambda b: -value[b])
    out = [Allocation(subject_id=b, action="set_limit", judgment_id=js[b].judgment_id if b in js else f"w{state.get('week')}:{b}",
                      amount=round(plan[b], 0), old_limit=old(b), drawn=drawn(b), priority=i, note=notes.get(b, ""))
           for i, b in enumerate(ranked)]
    if ctx.runlog:
        ctx.runlog.write_week(state.get("week", 0), "allocator.json",
                              {"funds": funds, "budget": budget, "in_use_after": total(), "allocations": [a.model_dump() for a in out]})
    return {"allocations": out}
