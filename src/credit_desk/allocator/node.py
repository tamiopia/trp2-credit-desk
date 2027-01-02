"""Allocator: fits the judge's proposals into the desk's funds.

Funds in use for a borrower are its limit, or its drawn amount where that is higher, so only unused
room can be freed. When money is short, in this order:
  1. unused room of weak borrowers, the riskiest first (weeks over the limit, suppliers waiting, outlook)
  2. raises for growth, starting with the borrowers least likely to keep trading
  3. help for weak borrowers short of their limit, which are carried in steps: it comes from idle
     money and other weak borrowers' room, never from healthy ones
  4. unused room of healthy borrowers, but never below their floor: the most they drew lately plus
     a buffer
  5. only when a healthy borrower has to be raised now, or the desk is already over its funds, and
     funds are still short: healthy ones' buffer over what they are forecast to need, but never to
     raise a borrower riskier than they are
  6. room given back to borrowers that are short because we cut their limit, and raises for a need
     forecast in the coming weeks
In the last weeks before limits freeze, needs are counted up to the valuation, since no limit can be
raised after that, and money still free in the very last week goes to sound borrowers as spare room.
Being over its funds stops every raise, and borrowers near their limit then run over it, so room is
counted as it will be funds_weeks_ahead from now, when those running over their limit have drawn more.
A healthy borrower forecast to need more than its limit is raised before it gets there. Help comes as soon as a
borrower is over its limit or keeps suppliers waiting, since weeks over the limit end in a stop; a
borrower whose outlook is past support_below_outlook_pct is let go instead.
A healthy borrower is never cut below what it is forecast to need at any time up to the valuation, a season
months away included: once the desk is over its funds, room taken too early can't be given back.
A borrower the judge wants to hold is cut only to get back within the desk's funds, never to pay for another
borrower's raise.
A raise is bounded by the desk's funds and the central bank's cap, nothing else.
"""
from __future__ import annotations

from ..memory.node import recall, remember
from ..risk import closed, riskiest_first, squeezed, standing
from ..schemas import Allocation
from ..signs import first_step, kind
from ..state import DeskContext, DeskState


def node(state: DeskState, ctx: DeskContext) -> dict:
    if state.get("skip") or not state.get("desk"):
        return {"allocations": []}
    return _fit(state, ctx)


def plan_limits(state: DeskState, ctx: DeskContext) -> dict[str, float]:
    """The limits the desk would set, without setting, remembering or logging anything."""
    return {a.subject_id: a.amount for a in _fit(state, ctx, dry=True)["allocations"]}


def _fit(state: DeskState, ctx: DeskContext, dry: bool = False) -> dict:
    desk = state["desk"]
    cfg = ctx.policy.get("allocation") or {}
    pct = lambda k, d: float(cfg.get(k, d)) / 100.0  # noqa: E731
    funds = desk.funds if desk.funds is not None else desk.in_use()
    js = {j.subject_id: j for j in state.get("judgments", [])}
    sig = {s.subject_id: s for s in state.get("signals", [])}
    rows = {b.borrower_id: b for b in desk.borrowers}
    old = {b: r.limit or 0.0 for b, r in rows.items()}
    drawn = {b: r.drawn or 0.0 for b, r in rows.items()}
    outlook = {b: js[b].outlook_pct if b in js else 50.0 for b in rows}
    stand = {b: standing(r, outlook[b], ctx) for b, r in rows.items()}
    held = {b for b in rows if b in js and js[b].decision == "hold"}     # cut only to get back within funds

    ahead = int(cfg.get("need_weeks_ahead", 3))
    raises_left = int((ctx.policy.get("quarter") or {}).get("weeks", 13)) - int(state.get("week") or 0)   # weeks after this one in which limits can move
    freeze = raises_left < int(cfg.get("freeze_lead_weeks", 4))
    path = {b: list(sig[b].need_path) if b in sig else [] for b in rows}
    ahead = max([ahead, *map(len, path.values())]) if freeze else ahead
    top = {b: max([drawn[b], *path[b][:ahead]]) for b in rows}                              # the most it will need soon
    whole = {b: max([drawn[b], *path[b]]) for b in rows}                                    # ...and up to the valuation
    grace = {b: ((recall(ctx, "first_limit", b) or {}).get("limit") or old[b]) * pct("suppliers_wait_pct", 10) for b in rows}
    soon = {b: 0.0 if closed(r) else max([0.0, *(p - grace[b] for p in path[b][:int(cfg.get("funds_weeks_ahead", 1))])])
            for b, r in rows.items()}                       # what it will have drawn whatever its limit, suppliers waiting first

    def needed(b: str) -> float:
        """What a healthy borrower can't do without: its forecast need and a little more. Never a raise."""
        return min(old[b], whole[b] * (1 + pct("need_buffer_pct", 10))) if path[b] else floor(b)

    def floor(b: str) -> float:
        """The least this borrower is left with. A floor is never a raise."""
        if stand[b] == "closed":
            return old[b]
        if stand[b] == "weak":
            keep = drawn[b] * (1 + (0.0 if kind(ctx, b) == "failing" else pct("weak_buffer_pct", 5)))
        else:
            first = (recall(ctx, "first_limit", b) or {}).get("limit") or old[b]
            peak = max(drawn[b], (sig[b].peak_drawn or 0.0) if b in sig else 0.0)
            keep = max(peak + max(peak * pct("healthy_buffer_pct", 25), first * pct("healthy_opening_pct", 15)),
                       whole[b] * (1 + pct("need_buffer_pct", 10)))
        return min(old[b], max(keep, 0.0))

    plan: dict[str, float] = {}
    for b, r in rows.items():
        if old[b] and not dry and recall(ctx, "first_limit", b) is None:
            remember(ctx, "first_limit", b, {"limit": old[b]})
        j = js.get(b)
        want = j.proposed_limit if j and j.proposed_limit is not None else old[b]
        if want > old[b] and drawn[b] < old[b] * pct("growth_use_pct", 80):
            want = old[b]                                   # it has room it doesn't use: more would only lock up funds
        plan[b] = old[b] if stand[b] == "closed" else max(want, floor(b)) if want < old[b] else want
    short = {b: top[b] * (1 + pct("need_buffer_pct", 10)) for b in rows
             if stand[b] == "healthy" and path[b] and top[b] > old[b] * 0.97}               # real needs, before they bite
    for b, want in short.items():
        plan[b] = max(plan[b], want)
    trial = {b: w for b in rows if stand[b] != "closed" and (w := first_step(b, state, ctx, outlook[b])) and w > old[b] + 0.5}
    for b, want in trial.items():                           # a tenth of what it asked first, to see where the money goes
        plan[b] = want
    short = {**{b: w for b, w in short.items() if b not in trial}, **trial}
    give_back = {b: w for b, r in rows.items() if (w := squeezed(r, ctx)) and (r.waiting or drawn[b] >= 0.9 * old[b])}
    for b, before in give_back.items():                     # we cut it and now it is short: back towards what it had
        plan[b] = max(plan[b], before)
    support = {}
    for b, r in rows.items():                               # short of its limit: decide now, not in its last week
        if stand[b] != "weak" or not (r.weeks_over or r.waiting) or outlook[b] >= float(cfg.get("support_below_outlook_pct", 85)):
            continue
        first = (recall(ctx, "first_limit", b) or {}).get("limit") or old[b]
        want = min(max([drawn[b] + (r.waiting or 0), *path[b][:1]]) * (1 + pct("weak_buffer_pct", 5)),
                   max(old[b], first * (1 + pct("support_most_pct", 25))))
        if want > max(plan[b], old[b]) + 0.5:
            support[b] = plan[b] = want
    wanted = dict(plan)

    def total() -> float:
        return sum(drawn[b] if closed(rows[b]) else max(v, drawn[b]) for b, v in plan.items())

    def coming(raises: bool = True) -> float:
        """Funds in use a few weeks on, if nothing else is done. Without raises: if nobody is raised either."""
        return sum(drawn[b] if closed(rows[b]) else max(v if raises else min(v, old[b]), drawn[b], soon[b])
                   for b, v in plan.items())

    def take(b: str, down_to: float, over: float, used: dict[str, float]) -> None:
        """Lower a limit by what that really frees: nothing under what is, or soon will be, drawn."""
        least = max(down_to, drawn[b], used[b])
        plan[b] -= min(max(0.0, plan[b] - least), over)

    weak = sorted((b for b in plan if stand[b] == "weak"), key=lambda b: riskiest_first(rows[b], outlook[b]))
    by_risk = sorted((b for b in plan if stand[b] != "closed"), key=lambda b: -outlook[b])
    healthy = [b for b in by_risk if stand[b] == "healthy"]
    for b in weak:                                          # 1. the riskiest borrowers' unused room
        if b not in support and b not in trial:
            take(b, floor(b), max(0.0, coming(raises=b not in held) - funds), soon)
    for b in by_risk:                                       # 2. growth
        if plan[b] > old[b] and b not in support and b not in give_back and b not in short:
            take(b, old[b], max(0.0, coming() - funds), soon)
    for b in sorted(support, key=lambda b: -outlook[b]):    # 3. help for weak ones: never out of healthy ones' room
        take(b, old[b], max(0.0, coming() - funds), soon)
    at_once = {*give_back, *trial, *(b for b in short if max(path[b][:2], default=0.0) > old[b]         # the limit bites this week or next...
                             or (raises_left <= 1 and top[b] > old[b]))}      # ...or limits are about to freeze, with a week in hand
    for b in sorted((b for b in plan if b in short and b not in at_once), key=lambda b: -outlook[b]):              # the others can wait for free money
        take(b, old[b], max(0.0, coming() - funds), soon)
    for b in healthy:                                       # 4. healthy borrowers, down to their floor
        if b not in give_back and b not in short:
            take(b, floor(b), max(0.0, coming(raises=b not in held) - funds), soon)
    def no_raises() -> float:
        return sum(drawn[b] if closed(rows[b]) else max(min(v, old[b]), drawn[b]) for b, v in plan.items())

    for b in healthy:                                       # 5. spare buffer over the forecast need goes...
        if b not in give_back and b not in short:
            pays = any(outlook[n] <= outlook[b] for n in at_once)       # ...to a borrower as sound, or to get back under funds
            take(b, needed(b), max(0.0, (total() if pays else no_raises()) - funds), drawn)
    for bs in (support, {*give_back, *short}):              # 6. what has to fit today: real needs are trimmed last
        for b in sorted((b for b in plan if b in bs), key=lambda b: -outlook[b]):
            take(b, old[b], max(0.0, total() - funds), drawn)
    spare = funds - total()
    if raises_left <= 0 and spare > 0:                      # 7. the last week: idle money is worth nothing after it
        sound = [b for b in healthy if top[b] > 0]
        share = spare / max(1.0, sum(top[b] for b in sound))
        for b in sound:
            plan[b] += top[b] * share
    if total() > funds + 0.5:                               # over funds the desk can't raise anyone
        plan = {b: min(v, old[b]) for b, v in plan.items()}
    notes = {}
    for b in plan:
        if plan[b] > old[b] + 0.5 and b in give_back:
            notes[b] = "room we cut earlier goes back: the business is healthy and short of its limit"
        elif plan[b] > old[b] + 0.5 and b in trial:
            notes[b] = "a first step of what it asked, to see in its account where the money goes before any more"
        elif plan[b] > old[b] + 0.5 and b in short:
            notes[b] = f"forecast to need up to {top[b]:.0f} in the next {ahead} weeks"
        elif plan[b] > old[b] + 0.5 and b in support:
            notes[b] = (f"carried: {rows[b].weeks_over} weeks over the limit and {rows[b].waiting:.0f} owed to suppliers, "
                        f"with a {outlook[b]:.0f}% chance of stopping")
        elif plan[b] > wanted[b] + 0.5:
            notes[b] = "limits stay as they are from now to the valuation: free funds left as room"
        elif plan[b] < old[b] - 0.5 and plan[b] < wanted[b] - 0.5:
            notes[b] = f"unused room freed: funds are short and this borrower is {stand[b]}"
        elif plan[b] < wanted[b] - 0.5:
            notes[b] = f"raise cut by {wanted[b] - plan[b]:.0f} to fit the desk's funds"
    ranked = sorted(plan, key=lambda b: outlook[b])
    out = [Allocation(subject_id=b, action="set_limit", judgment_id=js[b].judgment_id if b in js else f"w{state.get('week')}:{b}",
                      amount=round(plan[b], 0), old_limit=old[b], drawn=drawn[b], priority=i, note=notes.get(b, ""))
           for i, b in enumerate(ranked)]
    for b in trial if not dry else ():
        if plan[b] > old[b] + 0.5:
            remember(ctx, "step_due", b, {"week": int(state.get("week") or 0)})
    if ctx.runlog and not dry:
        ctx.runlog.write_week(state.get("week", 0), "allocator.json",
                              {"funds": funds, "in_use_after": total(), "in_use_soon": coming(), "need": top, "standing": stand,
                               "allocations": [a.model_dump() for a in out]})
    return {"allocations": out}
