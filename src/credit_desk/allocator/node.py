"""Allocator: fits the judge's proposals into the desk's funds.

Funds in use for a borrower are its limit, or its drawn amount where that is higher, so only unused
room can be freed. When money is short, in this order:
  1. unused room of weak borrowers, the riskiest first (weeks over the limit, suppliers waiting, outlook)
  2. raises for growth, starting with the borrowers least likely to keep trading
  3. help for weak borrowers short of their limit, which are carried in steps: it comes from idle
     money and other weak borrowers' room, never from healthy ones
  4. unused room of healthy borrowers, but never below their floor: the most they drew lately plus
     a buffer
  5. room given back to borrowers that are short because we cut their limit
If that isn't enough the desk stays over its funds, which only stops raises. Help comes as soon as a
borrower is over its limit or keeps suppliers waiting, since weeks over the limit end in a stop; a
borrower whose outlook is past support_below_outlook_pct is let go instead.
The reserve is kept out of raises. It is never a reason to cut anyone.
"""
from __future__ import annotations

from ..memory.node import recall, remember
from ..risk import closed, riskiest_first, squeezed, standing
from ..schemas import Allocation
from ..state import DeskContext, DeskState


def node(state: DeskState, ctx: DeskContext) -> dict:
    if state.get("skip") or not state.get("desk"):
        return {"allocations": []}
    desk = state["desk"]
    cfg = ctx.policy.get("allocation") or {}
    pct = lambda k, d: float(cfg.get(k, d)) / 100.0  # noqa: E731
    reserve = float((ctx.policy.get("funds") or {}).get("reserve_pct", 2.0)) / 100.0
    step = min(float((ctx.policy.get("moves") or {}).get("max_raise_pct", 25)),
               float((ctx.escalation or {}).get("raise_over_pct", 20))) / 100.0      # a bigger raise is held for a person
    funds = desk.funds if desk.funds is not None else desk.in_use()
    budget = funds * (1.0 - reserve)
    js = {j.subject_id: j for j in state.get("judgments", [])}
    sig = {s.subject_id: s for s in state.get("signals", [])}
    rows = {b.borrower_id: b for b in desk.borrowers}
    old = {b: r.limit or 0.0 for b, r in rows.items()}
    drawn = {b: r.drawn or 0.0 for b, r in rows.items()}
    outlook = {b: js[b].outlook_pct if b in js else 50.0 for b in rows}
    stand = {b: standing(r, outlook[b], ctx) for b, r in rows.items()}

    def floor(b: str) -> float:
        """The least this borrower is left with. A floor is never a raise."""
        if stand[b] == "closed":
            return old[b]
        if stand[b] == "weak":
            keep = drawn[b] * (1 + pct("weak_buffer_pct", 5))
        else:
            first = (recall(ctx, "first_limit", b) or {}).get("limit") or old[b]
            peak = max(drawn[b], (sig[b].peak_drawn or 0.0) if b in sig else 0.0)
            keep = peak + max(peak * pct("healthy_buffer_pct", 25), first * pct("healthy_opening_pct", 15))
        return min(old[b], max(keep, 0.0))

    plan: dict[str, float] = {}
    for b, r in rows.items():
        if old[b] and recall(ctx, "first_limit", b) is None:
            remember(ctx, "first_limit", b, {"limit": old[b]})
        j = js.get(b)
        want = j.proposed_limit if j and j.proposed_limit is not None else old[b]
        if want > old[b] and drawn[b] < old[b] * pct("growth_use_pct", 80):
            want = old[b]                                   # it has room it doesn't use: more would only lock up funds
        plan[b] = old[b] if stand[b] == "closed" else max(want, floor(b)) if want < old[b] else want
    give_back = {b: w for b, r in rows.items() if (w := squeezed(r, ctx)) and (r.waiting or drawn[b] >= 0.9 * old[b])}
    for b, before in give_back.items():                     # we cut it and now it is short: back towards what it had
        plan[b] = max(plan[b], min(before, old[b] * (1 + step)))
    support = {}
    for b, r in rows.items():                               # short of its limit: decide now, not in its last week
        if stand[b] != "weak" or not (r.weeks_over or r.waiting) or outlook[b] >= float(cfg.get("support_below_outlook_pct", 85)):
            continue
        first = (recall(ctx, "first_limit", b) or {}).get("limit") or old[b]
        want = min((drawn[b] + (r.waiting or 0)) * (1 + pct("weak_buffer_pct", 5)), old[b] * (1 + step),
                   max(old[b], first * (1 + pct("support_most_pct", 25))))
        if want > max(plan[b], old[b]) + 0.5:
            support[b] = plan[b] = want
    wanted = dict(plan)

    def total() -> float:
        return sum(drawn[b] if closed(rows[b]) else max(v, drawn[b]) for b, v in plan.items())

    def take(b: str, down_to: float, over: float) -> float:
        cut = min(max(0.0, max(plan[b], drawn[b]) - max(down_to, drawn[b])), over)
        plan[b] -= cut
        return cut

    def raises() -> bool:
        return any(plan[b] > old[b] for b in plan)

    weak = sorted((b for b in plan if stand[b] == "weak"), key=lambda b: riskiest_first(rows[b], outlook[b]))
    by_risk = sorted((b for b in plan if stand[b] != "closed"), key=lambda b: -outlook[b])
    healthy = [b for b in by_risk if stand[b] == "healthy"]
    for b in weak:                                          # 1. the riskiest borrowers' unused room
        if b not in support:
            take(b, floor(b), max(0.0, total() - (budget if raises() else funds)))
    for b in by_risk:                                       # 2. growth
        if plan[b] > old[b] and b not in support and b not in give_back:
            take(b, old[b], max(0.0, total() - budget))
    for b in sorted(support, key=lambda b: -outlook[b]):    # 3. help for weak ones: never out of healthy ones' room
        take(b, old[b], max(0.0, total() - funds))
    for b in healthy:                                       # 4. healthy borrowers, down to their floor
        if b not in give_back:
            take(b, floor(b), max(0.0, total() - funds))
    for b in sorted(give_back, key=lambda b: -outlook[b]):  # 5. room we owe back
        take(b, old[b], max(0.0, total() - funds))
    if total() > funds + 0.5:                               # over funds the desk can't raise anyone
        plan = {b: min(v, old[b]) for b, v in plan.items()}
    notes = {}
    for b in plan:
        if plan[b] > old[b] + 0.5 and b in give_back:
            notes[b] = "room we cut earlier goes back: the business is healthy and short of its limit"
        elif plan[b] > old[b] + 0.5 and b in support:
            notes[b] = (f"carried one step: {rows[b].weeks_over} weeks over the limit and {rows[b].waiting:.0f} owed to suppliers, "
                        f"with a {outlook[b]:.0f}% chance of stopping")
        elif plan[b] < old[b] - 0.5 and plan[b] < wanted[b] - 0.5:
            notes[b] = f"unused room freed: funds are short and this borrower is {stand[b]}"
        elif plan[b] < wanted[b] - 0.5:
            notes[b] = f"raise cut by {wanted[b] - plan[b]:.0f} to fit the desk's funds"
    ranked = sorted(plan, key=lambda b: outlook[b])
    out = [Allocation(subject_id=b, action="set_limit", judgment_id=js[b].judgment_id if b in js else f"w{state.get('week')}:{b}",
                      amount=round(plan[b], 0), old_limit=old[b], drawn=drawn[b], priority=i, note=notes.get(b, ""))
           for i, b in enumerate(ranked)]
    if ctx.runlog:
        ctx.runlog.write_week(state.get("week", 0), "allocator.json",
                              {"funds": funds, "budget": budget, "in_use_after": total(), "standing": stand,
                               "allocations": [a.model_dump() for a in out]})
    return {"allocations": out}
