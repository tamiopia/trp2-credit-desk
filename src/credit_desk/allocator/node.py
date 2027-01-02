"""Allocator: sets every limit from what each borrower really needs, and keeps the whole book inside the desk's funds.

Every borrower falls in one of these:
  failing    a closed file's plain sign (signs.py). No new money: its limit is what it has drawn.
  unproven   its main customer is going and it asks for money for something new. It gets a tenth of it once; until its
             account shows that money at work it gets nothing more (closed files 2 and 3).
  carried    everyone else. Its limit follows what it is forecast to need in the next need_weeks_ahead weeks.
Needs come from the forecast of each account (forecast.py), with two things added:
  lots       goods bought in whole lots get room only when a lot would sell for more than it costs (lots.py)
  suppliers  what a borrower makes its suppliers wait for, or stops buying when it stops trading, falls on the
             supplier that is on our book too, so it is added to that one's need before it happens (closed file 4)
The funds are shared in this order, and a raise never goes past what is free:
  1. what is drawn, whoever owes it: it can't be taken back
  2. the needs of carried borrowers: everybody's next week, then the later weeks of the sound, then of the doubtful. When
     they don't all fit, first those that save the most (the worth in the file and the loan that would be lost) for each
     birr of room. One past support_below_outlook_pct comes last in both
  3. room for lots that pay, as many as still fit in the weeks until they are sold: a lot skipped is lost for good
  4. something in hand for the later weeks (need_buffer_pct, weak_buffer_pct)
  5. the room borrowers had already
Limits can't move after the last week, so from freeze_lead_weeks before it needs are counted up to the valuation, and what
is left in the last week is shared out among the borrowers that are carried.
"""
from __future__ import annotations

from typing import Any

from .. import lots as whole_lots
from ..facts import shape
from ..facts.statement import weekly
from ..forecast import need_path
from ..memory.node import recall, remember
from ..risk import closed
from ..schemas import Allocation
from ..signs import first_step, kind, unproven
from ..state import DeskContext, DeskState


def node(state: DeskState, ctx: DeskContext) -> dict:
    if state.get("skip") or not state.get("desk"):
        return {"allocations": []}
    return _fit(state, ctx)


def plan_limits(state: DeskState, ctx: DeskContext) -> dict[str, float]:
    """The limits the desk would set, without setting, remembering or logging anything."""
    return {a.subject_id: a.amount for a in _fit(state, ctx, dry=True)["allocations"]}


def let_go(path: list[float], limit: float, grace: float, over: int, stop_after: int) -> tuple[list[float], list[float], int | None]:
    """A borrower held at `limit` from now on: (drawn, suppliers waiting) at the close of each week, and the week it stops."""
    drawn, waits = [], []
    for t, need in enumerate(path):
        w = min(max(0.0, need - limit), grace)
        drawn.append(need - w)
        waits.append(w)
        over = over + 1 if need - w > limit + 0.5 else 0
        if over >= stop_after:
            n = len(path) - t - 1
            return drawn + [drawn[-1]] * n, waits + [0.0] * n, t
    return drawn, waits, None


def _pays(bid: str, state: DeskState, week: int, trend: int) -> dict[str, float]:
    """Borrowers this one buys from, and what it pays each in a usual recent week."""
    names = {(b.name or "").strip().lower(): b.borrower_id for b in state["desk"].borrowers if b.name}
    out: dict[str, list[float]] = {}
    for line in weekly(((state.get("records") or {}).get(bid) or {}).get("statement"))[0]:
        if week - 3 * trend <= line["week"] < week:
            for who, v in (line.get("who") or {}).items():
                way, _, name = who.partition(": ")
                other = names.get(name.strip().lower())
                if way == "out" and other and other != bid:
                    out.setdefault(other, []).append(v)
    return {o: sorted(vs)[len(vs) // 2] for o, vs in out.items() if len(vs) > trend / 2}


def _fit(state: DeskState, ctx: DeskContext, dry: bool = False) -> dict:
    desk, week = state["desk"], int(state.get("week") or 0)
    cfg, quarter = ctx.policy.get("allocation") or {}, ctx.policy.get("quarter") or {}
    num = lambda k, d: float(cfg.get(k, d))  # noqa: E731
    funds = desk.funds if desk.funds is not None else desk.in_use()
    js = {j.subject_id: j for j in state.get("judgments", [])}
    sig = {s.subject_id: s for s in state.get("signals", [])}
    rows = {b.borrower_id: b for b in desk.borrowers}
    old = {b: r.limit or 0.0 for b, r in rows.items()}
    drawn = {b: max(r.drawn or 0.0, 0.0) for b, r in rows.items()}
    outlook = {b: js[b].outlook_pct if b in js else 50.0 for b in rows}
    live = [b for b, r in rows.items() if not closed(r)]
    recs, pages = state.get("records") or {}, state.get("pages") or {}
    files = {b: f if isinstance(f := (recs.get(b) or {}).get("file"), dict) else {} for b in rows}
    first = {b: (recall(ctx, "first_limit", b) or {}).get("limit") or old[b] for b in rows}
    grace = {b: first[b] * num("suppliers_wait_pct", 10) / 100.0 for b in rows}
    for b in rows:
        if old[b] and not dry and recall(ctx, "first_limit", b) is None:
            remember(ctx, "first_limit", b, {"limit": old[b]})
    left = int(quarter.get("weeks", 13)) - week                             # weeks after this one in which limits can move
    stop_after, trend = int(num("stops_after_weeks_over", 5)), int(num("trend_weeks", 4))

    # who is failing, who still has to prove itself
    stand: dict[str, str] = {}
    trial: dict[str, float] = {}
    for b, r in rows.items():
        sign = kind(ctx, b)
        step = first_step(b, state, ctx, outlook[b]) if b in live else None
        if b not in live:
            stand[b] = "closed"
        elif sign == "failing":
            stand[b] = "failing"
        elif step and step > old[b] + 0.5:
            stand[b], trial[b] = "unproven", step
        elif sign != "sound" and unproven(b, state, ctx):
            stand[b] = "unproven"
        else:
            stand[b] = "carried"

    # needs, without lots that wouldn't pay
    path = {b: [max(0.0, p) for p in sig[b].need_path] if b in sig and b in live else [] for b in rows}
    sold: dict[str, float] = {}                                             # money lots bring in this week
    room: dict[str, tuple[float, int, int]] = {}                            # lots that pay: cost of one, weeks until sold, how many more are bought
    skip: dict[str, float] = {}                                             # lots that don't pay: what one costs
    named = whole_lots.goods(shape.to_text(pages.get("handbook")))
    index = whole_lots.prices(pages.get("market"))
    for b in live if named else ():
        series = weekly((recs.get(b) or {}).get("statement"))[0]
        lot = whole_lots.read(series, str(files[b].get("sector") or ""), named, first[b] * num("lot_least_pct", 10) / 100.0, recall(ctx, "lots", b)) if path[b] else None
        if not lot:
            continue
        if not dry:
            remember(ctx, "lots", b, {k: lot[k] for k in ("buy", "sell", "gap")})
        bare = need_path(whole_lots.without(series, lot), rows[b].drawn + (rows[b].waiting or 0), week, len(path[b]), trend, float(quarter.get("interest_week_pct", 0)),
                         {(r.name or "").strip().lower() for r in desk.borrowers if r.name})
        if not bare:
            continue
        got, due = 0.0, whole_lots.still_to_sell(lot, week)
        sold[b] = due.get(week, 0.0)
        for t in range(len(bare)):
            got += due.get(week + t, 0.0)
            bare[t] = max(0.0, bare[t] - got)
        weekly_buyer = any(week - trend * 2 <= w < week for w in lot["costs"]) and all(
            any(w + k in lot["costs"] for k in range(1, trend + 1)) for w in lot["costs"] if w < week - trend and w + trend < week)
        seen = str((recall(ctx, "signs", b) or {}).get("why") or "")
        pays = whole_lots.pay(lot, index, week, advance=kind(ctx, b) == "sound" and "advance" in seen or whole_lots.advanced(lot, week))
        cost = whole_lots.size(lot, week)
        more = lot["gap"] if weekly_buyer else sum(1 for w in lot["costs"] if week <= w + 52 < week + lot["gap"])
        if pays and cost and more:
            room[b] = (cost, lot["gap"], more)
        elif cost:
            skip[b] = cost
        path[b] = bare
    carried = [b for b in live if stand[b] == "carried"]

    # what those we let go leave to the suppliers on our book
    held = {b: min(old[b], drawn[b]) for b in live if stand[b] != "carried"}
    after = {b: let_go(path[b], trial.get(b, held[b]), grace[b], rows[b].weeks_over or 0, stop_after) for b in held}
    extra = {b: [0.0] * len(path[b]) for b in live}
    for b in rows:
        owes = after.get(b)
        for s, sum_ in (_pays(b, state, week, trend) if b in live else recall(ctx, "buys_from", b) or {}).items():
            if s not in extra:
                continue
            n, total = len(extra[s]), 0.0
            stop = owes[2] if owes else None
            if b not in live:
                stop = int((recall(ctx, "stopped", b) or {}).get("week", week)) - week
            was = rows[b].waiting or 0.0
            for t in range(n):
                if owes and t < len(owes[1]) and (stop is None or t <= stop):
                    total += num("passed_on_pct", 70) / 100.0 * (owes[1][t] - was)
                    was = owes[1][t]
                if stop is not None:
                    since = t - stop
                    if 0 <= since < num("unpaid_weeks", 3):
                        total += sum_
                    elif 0 <= since < num("unsold_weeks", 9):
                        total += sum_ * num("unsold_pct", 46) / 100.0
                extra[s][t] += total
        if b in live and not dry:
            remember(ctx, "buys_from", b, _pays(b, state, week, trend) or recall(ctx, "buys_from", b) or {})
        elif b not in live and not dry and not recall(ctx, "stopped", b):
            remember(ctx, "stopped", b, {"week": week})
    for b in carried:
        path[b] = [p + e for p, e in zip(path[b], extra[b])]

    ahead = int(num("need_weeks_ahead", 2))
    doubted = {b for b in carried if outlook[b] >= num("risky_outlook_pct", 35) and kind(ctx, b) != "sound"}
    hopeless = {b for b in doubted if outlook[b] >= num("support_below_outlook_pct", 85)}
    freeze = left < int(num("freeze_lead_weeks", 3))
    need, top, next_week, small = {}, {}, {}, {}
    for b in carried:
        r = rows[b]
        near = path[b] if freeze else path[b][:ahead]
        need[b] = max([drawn[b] + (r.waiting or 0.0), *near]) if near else max(old[b], drawn[b] + (r.waiting or 0.0))
        next_week[b] = max([drawn[b], *path[b][:1]]) if near else need[b]
        top[b] = need[b] * (1 + num("weak_buffer_pct" if b in doubted else "need_buffer_pct", 10) / 100.0) if near else need[b]
        small[b] = 1 + num("close_buffer_pct", 2) / 100.0 if near else 1.0      # without a forecast nobody is raised on a guess
    cap = {}                                                # the doubtful: raised only once they are short, or when limits are about to freeze; in steps, plus what their buyers on our book leave them
    for b in doubted:
        steps = first[b] * (1 + num("support_most_pct", 25) / 100.0) + max([0.0, *extra[b]])
        most = max(min(old[b], drawn[b]), steps)
        cap[b] = most if rows[b].weeks_over or rows[b].waiting or freeze else min(most, max(old[b], max([0.0, *extra[b]]) and need[b]))
    plan = {b: old[b] if b not in live else min(drawn[b], old[b] if b in hopeless else cap.get(b, drawn[b])) if b in carried else trial.get(b, held[b]) for b in rows}

    def total() -> float:
        return sum(drawn[b] if b not in live else max(v, drawn[b]) for b, v in plan.items())

    with_ = {m: [o for o in g.members if o != m and o in rows] for g in state.get("groups", []) for m in g.members}

    def give(b: str, upto: float) -> None:
        if desk.borrower_cap:                               # the desk page's figure for one borrower or group: what it can't have goes to others
            upto = min(upto, max(plan[b], desk.borrower_cap - sum(max(plan[o], drawn[o]) for o in with_.get(b, []))))
        if b in skip:                                       # never enough for a lot that would sell at a loss: this week's sales pay for part of it
            upto = min(upto, max(need[b], drawn[b] - sold[b] + 0.9 * skip[b]))
        upto = min(upto, cap.get(b, upto))
        more = max(0.0, upto - max(plan[b], drawn[b]))
        plan[b] = max(plan[b], min(upto, max(plan[b], drawn[b]) + max(0.0, min(more, funds - total()))))

    def saves(b: str) -> float:
        """What carrying it saves for each birr of room it takes."""
        stake = float(files[b].get("valued_last_year") or 0.0) + drawn[b] * (1 - num("recovered_pct", 30) / 100.0)
        return (1 - min(outlook[b], 90.0) / 100.0) * stake / max(1.0, need[b] * small[b] - drawn[b])

    if total() > funds:                                     # what is drawn is over the funds already: nobody can be raised this
        for b in carried:                                   # week whatever is cut, so what they need of the room they have stays
            keep = min(old[b], top[b] if b not in skip else max(need[b], drawn[b] - sold[b] + 0.9 * skip[b]))
            plan[b] = max(plan[b], keep)
    for b in trial:                                         # a trial waits for free money
        if total() > funds:
            plan[b] = held[b]
    order = sorted((b for b in carried if b not in hopeless), key=saves, reverse=True)
    sound, doubtful = [b for b in order if b not in doubted], [b for b in order if b in doubted]
    for b in order if left > 0 else ():                     # 2. everybody's next week first
        give(b, next_week[b] * small[b])
    for b in sorted(hopeless, key=saves, reverse=True) if left > 0 else ():     # ...those least likely to live after the others, no margin
        give(b, next_week[b])
    for b in sound if left > 0 else ():                     # ...with something in hand for the sound
        give(b, next_week[b] * top[b] / max(1.0, need[b]))
    for group in (sound, doubtful):                         # ...then their later weeks, the sound before the doubtful
        for weeks in range(2, ahead + 1) if left > 0 else ():
            for b in group:
                give(b, max([next_week[b], *path[b][:weeks]]) * small[b])
        for b in group:
            give(b, need[b] * small[b])
    for b in sorted((b for b in room if b in carried), key=saves, reverse=True):      # 3. lots that pay, before anybody's margin: a skipped one is lost for good
        if b in carried:
            cost, gap, more = room[b]
            tight = 0.0                                     # the fullest week until they are sold, if everyone gets what it needs
            for t in range(min(gap, len(path[b]))):
                use = sum(drawn[o] for o in rows if o not in live)
                use += sum(max(drawn[o], path[o][t] if t < len(path[o]) else drawn[o]) * small[o] for o in carried)
                use += sum(after[o][0][t] if t < len(after[o][0]) else drawn[o] for o in after)
                tight = max(tight, use)
            n = min(more, int(max(0.0, funds - tight) // cost))
            if n and freeze and path[b]:                    # lots it holds are sold while it buys the next ones: the most at a time, and one bought before a sale comes in
                top_up = max(p + cost * sum(1 for i in range(n) if i <= t < i + gap) for t, p in enumerate(path[b]))
                give(b, max(need[b], top_up) * small[b] + cost)
            elif n:
                give(b, need[b] * small[b] + n * cost)
    for b in [*sound, *doubtful]:                           # 4. something in hand for the later weeks
        give(b, max(top[b], plan[b]))
    for b in sorted(hopeless, key=saves, reverse=True):     # ...and last, out of money nobody else needs, those least likely to live: what they need, no margin
        give(b, need[b])
    for b in [*order, *hopeless]:                           # 5. the room they had
        give(b, max(old[b], plan[b]))
    spare = funds - total()
    if left <= 0 and spare > 0:
        share = spare / max(1.0, sum(need[b] for b in order))
        for b in order:
            plan[b] += need[b] * share
    if total() > funds + 0.5:                               # over funds the desk can't raise anyone
        plan = {b: min(v, old[b]) for b, v in plan.items()}

    notes = {}
    for b in plan:
        if b in trial and plan[b] > old[b] + 0.5:
            notes[b] = "a first step of what it asked, to see in its account where the money goes before any more"
        elif stand[b] == "failing" and plan[b] < old[b] - 0.5:
            notes[b] = "no new money: the limit is what it has drawn"
        elif stand[b] == "unproven" and plan[b] < old[b] - 0.5:
            notes[b] = "no more money until its account shows the first step at work"
        elif b in carried and plan[b] > old[b] + 0.5:
            notes[b] = f"forecast to need {need[b]:.0f}" + (" up to the valuation" if freeze else f" in the next {ahead} weeks") + (", and lots that sell for more than they cost" if b in room else "")
        elif b in carried and plan[b] < old[b] - 0.5:
            notes[b] = f"room it doesn't need freed: it is forecast to need {need[b]:.0f}"
    ranked = sorted(plan, key=lambda b: outlook[b])
    out = [Allocation(subject_id=b, action="set_limit", judgment_id=js[b].judgment_id if b in js else f"w{week}:{b}",
                      amount=float(int(plan[b] + 1e-6)), old_limit=old[b], drawn=drawn[b], priority=i, note=notes.get(b, ""))
           for i, b in enumerate(ranked)]
    for b in trial if not dry else ():
        if plan[b] > old[b] + 0.5:
            remember(ctx, "step_due", b, {"week": week})
    if ctx.runlog and not dry:
        ctx.runlog.write_week(week, "allocator.json",
                              {"funds": funds, "in_use_after": total(), "need": need, "standing": stand, "lots": {b: list(v) for b, v in room.items()},
                               "from_buyers": {b: round(max(v), 0) for b, v in extra.items() if v and max(v) > 1},
                               "allocations": [a.model_dump() for a in out]})
    return {"allocations": out}
