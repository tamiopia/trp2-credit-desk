"""Visits: the officer goes out before any limit is set, and what was seen counts the same week.

The week's visits go first to borrowers nobody has seen yet, those whose limit the desk would move most on
this week's figures before the rest. With everybody seen, a visit goes where the judge says it could change
the call, a repeat of an unchanged report last. The judge then looks again at the borrowers just visited.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Any

from ..judge.node import judge_again
from ..memory.node import recall, search
from ..risk import closed
from ..schemas import ScheduledAction
from ..state import DeskContext, DeskState


def choose(state: DeskState, ctx: DeskContext) -> list[str]:
    from ..allocator.node import plan_limits

    week, desk, cfg = state.get("week", 0), state["desk"], ctx.policy.get("officer") or {}
    left = int(cfg.get("visits_per_week", 2)) - sum(1 for v in search(ctx, "visits", limit=1000) if int(v.get("week") or -1) == week)
    if left <= 0:
        return []
    again, again_same = int(cfg.get("revisit_weeks", 2)), int(cfg.get("same_report_weeks", 6))
    wanted = plan_limits(state, ctx)
    cands = []
    for j in state.get("judgments", []):
        row, last = desk.row(j.subject_id), recall(ctx, "visits", j.subject_id)
        if closed(row) or (last and week - int(last.get("week") or -99) < (again_same if last.get("same") else again)):
            continue
        move = abs(wanted.get(j.subject_id, row.limit or 0.0) - (row.limit or 0.0)) if not last else 0.0
        cands.append((not last, move, j.visit_value, j.subject_id))
    return [c[-1] for c in sorted(cands, reverse=True)[:left]]


def node(state: DeskState, ctx: DeskContext) -> dict:
    from ..scheduler.node import idempotency_key, send

    if state.get("skip") or not state.get("desk") or not state.get("judgments"):
        return {}
    tick = f"w{state.get('week', 0)}"
    done, errors = [], []
    for bid in choose(state, ctx):
        a = send(ScheduledAction(action_id=f"{tick}:send_officer:{bid}", subject_id=bid, action="send_officer", run_at_tick=tick,
                                 idempotency_key=idempotency_key(tick, "send_officer", bid)), ctx)
        done.append(a)
        if a.error:
            errors.append(f"visits: {bid}: {a.error}")
    out: dict[str, Any] = {"visited": done}
    seen = [a.subject_id for a in done if a.sent]
    if seen and ctx.llm is not None:
        with ThreadPoolExecutor(max_workers=len(seen)) as pool:
            again = list(pool.map(lambda b: judge_again(state, ctx, b), seen))
        new = {j.subject_id: j for j, _, e in again if e is None}       # an answer that failed leaves the first one standing
        out["judgments"] = [new.get(j.subject_id, j) for j in state["judgments"]]
        out["costs"] = [c for _, c, _ in again if c]
        errors += [e for _, _, e in again if e]
    if ctx.runlog:
        ctx.runlog.write_week(state.get("week", 0), "visits.json", {"seen": {a.subject_id: a.result for a in done},
                                                                    "judged_again": [j.model_dump() for j in out.get("judgments", []) if j.subject_id in seen]})
    if errors:
        out["errors"] = errors
    return out
