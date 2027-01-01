"""Scheduler: sends the week's moves, each once.

Order: limits that go down first (they free funds), then the rest; security where the judge asked
of a weak borrower (risk.py) and none is registered yet, at most the harsh steps left in the window; two officer visits to the borrowers where a visit could change the
call most, those never visited first and repeats of an unchanged report last; outlooks in the weeks set in policy.yaml.
A limit that stays as it is isn't sent, and nothing goes to a borrower that stopped trading: the
run closes its file, and each call costs time the week doesn't have.
Every write has an idempotency key kept in memory (SQLite), so a repeat tick, a retry or a restart
never sends a move twice. Escalated moves are held at the old limit.
"""
from __future__ import annotations

import hashlib
from typing import Any

from ..memory.node import recall, remember
from ..risk import closed, harsh_left, standing
from ..schemas import ScheduledAction
from ..state import DeskContext, DeskState
from ..tools.mcp import Unauthorized


def idempotency_key(*parts: Any) -> str:
    return hashlib.sha256("|".join(str(p) for p in parts).encode()).hexdigest()[:24]


def secured(row: Any) -> bool:
    return bool(row and "regist" in (row.security or "").lower())


def pressed(row: Any, ctx: DeskContext) -> bool:
    """Short of money today. One with plenty of room left isn't, whatever its trend: a season looks like that,
    and a good customer may leave when asked for security."""
    use = float((ctx.policy.get("moves") or {}).get("security_use_pct", 80)) / 100.0
    return bool(row.weeks_over or row.waiting or (row.drawn or 0.0) >= (row.limit or 0.0) * use)


def why_move(old: float, new: float, j: Any, note: str) -> str:
    """The reason sent with a limit: what is done and why, and never the judge's words for another move."""
    did = f"Limit {'raised' if new > old else 'cut'} from {old:.0f} to {new:.0f}"
    meant = (j.proposed_limit if j and j.proposed_limit is not None else old) - old
    if j and j.rationale and meant * (new - old) > 0:
        return f"{did}: {j.rationale}" + (f" ({note})" if note else "")
    return f"{did}: {note or 'fitted to the desk funds and checks'}"


def harsh_cut(row: Any, amount: float | None, ctx: DeskContext) -> bool:
    """A limit under what is drawn and more than 3% under the old limit."""
    pct = float((ctx.policy.get("moves") or {}).get("harsh_step_pct", 3.0)) / 100.0
    return bool(row and amount is not None and amount < (row.drawn or 0.0) and amount < (row.limit or 0.0) * (1 - pct))


def plan(state: DeskState, ctx: DeskContext) -> list[ScheduledAction]:
    week = state.get("week", 0)
    tick = f"w{week}"
    desk = state["desk"]
    js = {j.subject_id: j for j in state.get("judgments", [])}
    held = {e.subject_id for e in state.get("escalations", [])}
    notes = {a.subject_id: a.note for a in state.get("allocations", [])}
    acts: list[ScheduledAction] = []
    limits = []
    for v in state.get("verdicts", []):
        row = desk.row(v.subject_id)
        old = row.limit if row else None
        j = js.get(v.subject_id)
        amount = old if v.subject_id in held else v.amount
        if amount is None or closed(row) or (old is not None and round(amount) == round(old)):
            continue
        reason = why_move(old or 0.0, amount, j, notes.get(v.subject_id, ""))
        if v.subject_id in held:
            reason = "held at the current limit for review: " + next(e.reason for e in state["escalations"] if e.subject_id == v.subject_id)
        elif v.corrected:
            reason = f"{reason} (corrected by the desk's checks: {v.reason})"
        limits.append((amount - (old or 0.0), ScheduledAction(
            action_id=f"{tick}:set_limit:{v.subject_id}", subject_id=v.subject_id, action="set_limit", run_at_tick=tick,
            idempotency_key=idempotency_key(tick, "set_limit", v.subject_id), amount=float(amount), reason=reason[:1000],
            harsh=harsh_cut(row, amount, ctx), args={"from": old, "standing": standing(row, j.outlook_pct if j else 0.0, ctx)})))
    acts += [a for _, a in sorted(limits, key=lambda x: x[0])]          # cuts first
    steps = harsh_left(ctx, week) - sum(1 for _, a in limits if harsh_cut(desk.row(a.subject_id), a.amount, ctx))
    ask = [bid for bid, j in js.items() if j.ask_security and standing(desk.row(bid), j.outlook_pct, ctx) == "weak"
           and pressed(desk.row(bid), ctx) and not secured(desk.row(bid)) and not recall(ctx, "security", bid)]
    ask.sort(key=lambda b: -js[b].outlook_pct * (desk.row(b).drawn or 0.0))      # where most could be lost
    for bid in ask[:max(0, steps)]:
        j = js[bid]
        acts.append(ScheduledAction(action_id=f"{tick}:ask_security:{bid}", subject_id=bid, action="ask_security",
                                    run_at_tick=tick, idempotency_key=idempotency_key("ask_security", bid), harsh=True,
                                    reason=(j.rationale or "risk is rising")[:1000]))
    visits = int((ctx.policy.get("officer") or {}).get("visits_per_week", 2))
    from ..memory.node import search

    visits -= sum(1 for v in search(ctx, "visits", limit=1000) if int(v.get("week") or -1) == week)
    cfg = ctx.policy.get("officer") or {}
    again, again_same, new = int(cfg.get("revisit_weeks", 2)), int(cfg.get("same_report_weeks", 6)), float(cfg.get("never_visited_bonus", 0.3))
    cands = []
    for bid, j in js.items():
        last = recall(ctx, "visits", bid)
        if last and week - int(last.get("week") or -99) < (again_same if last.get("same") else again):
            continue
        if closed(desk.row(bid)):
            continue
        cands.append((j.visit_value + (0.2 if j.source == "fallback" else 0) + (0 if last else new), bid))
    for _, bid in sorted(cands, reverse=True)[:max(0, visits)]:
        acts.append(ScheduledAction(action_id=f"{tick}:send_officer:{bid}", subject_id=bid, action="send_officer",
                                    run_at_tick=tick, idempotency_key=idempotency_key(tick, "send_officer", bid)))
    weeks = [int(w) for w in (ctx.policy.get("outlook") or {}).get("weeks", [2, 6, 10])]
    if week in weeks and js:
        chances = {bid: round(j.outlook_pct, 1) for bid, j in sorted(js.items())}
        acts.append(ScheduledAction(action_id=f"{tick}:file_outlook", subject_id="*", action="file_outlook", run_at_tick=tick,
                                    idempotency_key=idempotency_key(tick, "file_outlook"), args={"chances": chances}))
    return acts


def send(act: ScheduledAction, ctx: DeskContext) -> ScheduledAction:
    if recall(ctx, "scheduled", act.idempotency_key) is not None:
        act.result = "already sent"
        return act
    kw: dict[str, Any] = {"idempotency_key": act.idempotency_key}
    if act.action == "set_limit":
        kw.update(borrower=act.subject_id, limit=act.amount, reason=act.reason)
    elif act.action == "ask_security":
        kw.update(borrower=act.subject_id, reason=act.reason)
    elif act.action == "send_officer":
        kw.update(borrower=act.subject_id)
    elif act.action == "file_outlook":
        kw.update(chances=act.args["chances"])
    remember(ctx, "scheduled", act.idempotency_key, {"state": "sending", **act.model_dump(exclude={"result"})})
    try:
        act.result = ctx.tools.call(act.action, **kw)
        act.sent = True
    except Unauthorized:
        raise
    except Exception as e:
        act.error = str(e)[:300]
        ctx.store.delete((ctx.settings.get("memory", {}).get("namespace", "credit_desk"), "scheduled"), act.idempotency_key)
        return act
    remember(ctx, "scheduled", act.idempotency_key, {"state": "sent", **act.model_dump(exclude={"result"})})
    if act.action == "set_limit" and (act.args.get("from") or 0) > (act.amount or 0):
        was = recall(ctx, "cuts", act.subject_id)        # a second cut keeps the limit from before the first
        first = was["from"] if was and was["standing"] == "healthy" == act.args["standing"] else act.args["from"]
        remember(ctx, "cuts", act.subject_id, {"week": int(act.run_at_tick[1:]), "from": max(first, act.args["from"]),
                                               "standing": act.args["standing"]})
    if act.harsh:
        remember(ctx, "harsh", act.idempotency_key, {"week": int(act.run_at_tick[1:])})
    if act.action == "ask_security":
        remember(ctx, "security", act.subject_id, {"week": act.run_at_tick})
    if act.action == "send_officer":
        before = recall(ctx, "visits", act.subject_id)
        remember(ctx, "visits", act.subject_id, {"week": int(act.run_at_tick[1:]), "result": act.result,
                                                 "same": bool(before and before.get("result") == act.result)})
    return act


def node(state: DeskState, ctx: DeskContext) -> dict:
    if state.get("skip") or not state.get("desk"):
        return {"scheduled": []}
    acts = plan(state, ctx)
    errors = []
    done = []
    for a in acts:
        try:
            done.append(send(a, ctx))
        except Unauthorized as e:
            errors.append(f"scheduler: {e}; stopped sending")
            break
        if a.error:
            errors.append(f"scheduler: {a.action} {a.subject_id}: {a.error}")
    if ctx.runlog:
        ctx.runlog.write_week(state.get("week", 0), "scheduler.json", [a.model_dump() for a in done])
    out: dict = {"scheduled": done}
    if errors:
        out["errors"] = errors
    return out
