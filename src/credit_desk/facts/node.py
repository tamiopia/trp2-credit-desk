"""Fact builder (with the reader).

Reads the week (reader.py), then turns records into facts tied to record ids, and works out each
borrower's signals from its statement in code. Officer visit notes from last week go through the
small notes reader (notes_reader.py) for fixed fields only.
"""
from __future__ import annotations

from typing import Any

from ..forecast import need_path, weeks_to_read
from ..memory.node import recall, remember, search
from ..risk import closed
from ..rules import learn, most_weeks, read_apart_from
from ..schemas import DeskSnapshot, Fact, RawEvent, Signals
from ..state import DeskContext, DeskState
from . import shape
from .notes_reader import read_note
from .reader import read_week
from .statement import weekly


def statement_series(raw: Any) -> list[dict[str, Any]]:
    """One line per week: money in, money out, what was owed when the statement says it, and who paid whom."""
    return weekly(raw)[0]


def tool_weeks(ctx: DeskContext) -> int | None:
    return most_weeks(ctx.tools.says("read_statement")) if hasattr(ctx.tools, "says") else None


def statement_weeks(ctx: DeskContext) -> int:
    """Weeks to ask for in one call: what a refusal taught us this run, else what the tool says, else the config."""
    cfg = ctx.policy.get("statement") or {}
    learnt = (recall(ctx, "rules", "statement_weeks") or {}).get("weeks")
    return int(learnt or tool_weeks(ctx) or cfg.get("weeks_back", 8))


def weeks_wanted(ctx: DeskContext, week: int, borrowers: int) -> list[int]:
    """Which closed weeks to have: the recent ones and, unless the run allows too few calls, last year's."""
    cfg, al = ctx.policy.get("statement") or {}, ctx.policy.get("allocation") or {}
    back, trend, last = int(cfg.get("weeks_wanted", 12)), int(al.get("trend_weeks", 4)), last_week(ctx)
    props = ((getattr(ctx.tools, "schemas", None) or {}).get("credit_read_statement") or {}).get("properties") or {}
    earliest = min((p["minimum"] for p in props.values() if isinstance(p, dict) and isinstance(p.get("minimum"), int)), default=None)
    most = ctx.extras.get("max_calls")
    quarter = int((ctx.policy.get("quarter") or {}).get("weeks", 13))
    extra = borrowers * (last // max(1, statement_weeks(ctx)) + 2)
    if not cfg.get("last_year", True) or (most and most < quarter * (3 * borrowers + 7) + extra):
        last = -999
    return weeks_to_read(week, back, last, trend, earliest)


def last_week(ctx: DeskContext) -> int:
    """The week the book is valued."""
    q = ctx.policy.get("quarter") or {}
    return int(q.get("weeks", 13)) + int(q.get("weeks_after", 13))


def _mean(xs: list[float]) -> float | None:
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def worked_back(series: list[dict], row: Any, week: int, interest_pct: float = 0.0) -> list[dict]:
    """What was owed at the close of each week, when the statement doesn't say: from what is owed today,
    suppliers still waiting included, back through each week's money out less money in."""
    if not series or row.drawn is None or any(r.get("drawn") is not None for r in series):
        return series
    owed, out = (row.drawn or 0.0) + (row.waiting or 0.0), []
    for i, r in enumerate(reversed(series)):
        if r["week"] != week - 1 - i:                       # a week is missing: what was owed before it isn't known
            out.append(dict(r))
            continue
        out.append({**r, "drawn": round(owed, 1), "worked_out": True})
        owed = (owed - (r["out"] or 0.0) + (r["in"] or 0.0)) / (1 + interest_pct / 100.0)
    return out[::-1]


def signals_for(bid: str, series: list[dict], limit: float | None, drawn: float | None, rec_id: str) -> Signals:
    ins = [r["in"] for r in series]
    recent, earlier = _mean(ins[-4:]), _mean(ins[-8:-4])
    trend = round((recent - earlier) / earlier * 100, 1) if recent is not None and earlier else None
    drawns = [r["drawn"] for r in series if r["drawn"] is not None]
    dchg = round(drawns[-1] - drawns[-5], 1) if len(drawns) >= 5 else None
    head = round(limit - drawn, 1) if limit is not None and drawn is not None else None
    use = round(drawn / limit * 100, 1) if limit and drawn is not None else None
    peak = max([d for d in (*drawns[-8:], drawn) if d is not None], default=None)
    return Signals(subject_id=bid, peak_drawn=peak, weeks_seen=len(series), inflow_recent=recent and round(recent, 1),
                   inflow_earlier=earlier and round(earlier, 1), inflow_trend_pct=trend, drawn_change=dchg,
                   headroom=head, use_pct=use, record_ids=[rec_id])


def node(state: DeskState, ctx: DeskContext) -> dict:
    if state.get("skip"):
        return {}
    if state["tick"].final:                 # the valuation tick: record who stopped trading, decide nothing
        from .reader import parse_desk

        raw = ctx.tools.call("read_desk")
        desk = parse_desk(raw)
        if ctx.runlog:
            ctx.runlog.write_json("valuation.json", {"desk": raw, "borrowers": [b.model_dump() for b in desk.borrowers]})
        return {"desk": desk, "skip": True}
    week_hint = state.get("week") or state["tick"].week
    pages_have = recall(ctx, "pages", "all")
    got = read_week(ctx.tools, ctx.runlog, week_hint, pages_have,
                    weeks_back=lambda wk, n: weeks_wanted(ctx, wk, n), span=statement_weeks(ctx),
                    accounts={k["id"]: {int(r["week"]): r for r in k["weeks"]} for k in search(ctx, "accounts", limit=1000)},
                    alone_from=read_apart_from(ctx.tools.says("read_statement")) if hasattr(ctx.tools, "says") else None,
                    on_shorter=lambda n: remember(ctx, "rules", "statement_weeks", {"weeks": n, "from": "refusal"}),
                    parallel=int((ctx.settings.get("tools") or {}).get("parallel", 1)), reopen=ctx.extras.get("open"),
                    ready_for_s=float((ctx.settings.get("tools") or {}).get("ready_for_s", 30)),
                    wait_s=float((ctx.settings.get("tools") or {}).get("ready_wait_s", 5)))
    desk: DeskSnapshot = got["desk"]
    week = got["week"]
    if not desk.borrowers:            # not ready: work nothing and leave the tick open, so a repeat works it
        return {"desk": desk, "week": week, "skip": True, "errors": ["facts: the desk shows no borrowers yet"]}
    ctx.extras["week"] = week
    for bid, account in got["accounts"].items():
        remember(ctx, "accounts", bid, {"id": bid, "weeks": [account[w] for w in sorted(account)]})
    rules = learn(ctx, shape.to_text(got["pages"].get("handbook")), shape.to_text(got["pages"].get("closed-files")))
    if ctx.runlog:
        learnt = recall(ctx, "rules", "statement_weeks") or {"weeks": statement_weeks(ctx), "from": "tool" if tool_weeks(ctx) else "config"}
        ctx.runlog.write_json("rules.json", {**rules, "statement.weeks": {"value": learnt["weeks"], "from": learnt["from"]}})
    facts: list[Fact] = []
    sigs: list[Signals] = []
    notes, costs = [], []
    for b in desk.borrowers:
        bid = b.borrower_id
        if b.limit is not None:
            facts.append(Fact(fact_id=f"{bid}:limit:desk", subject_id=bid, field="limit", value=b.limit,
                              record_ids=[desk.record_id], source="desk", week=week))
        if b.drawn is not None:
            facts.append(Fact(fact_id=f"{bid}:drawn:desk", subject_id=bid, field="drawn", value=b.drawn,
                              record_ids=[desk.record_id], source="desk", week=week))
        rec = got["records"].get(bid, {})
        st_id = f"statement:{bid}:w{week}"
        series = worked_back(statement_series(rec.get("statement")), b, week,
                             float((ctx.policy.get("quarter") or {}).get("interest_week_pct", 0)))
        if isinstance(rec.get("statement"), dict):
            rec["statement"] = {**rec["statement"], "weeks": series}        # what the judge and the chains see
        if series and not series[-1].get("worked_out") and series[-1]["drawn"] is not None:
            facts.append(Fact(fact_id=f"{bid}:drawn:statement", subject_id=bid, field="drawn",
                              value=series[-1]["drawn"], record_ids=[st_id], source="statement", week=week))
        file_raw = rec.get("file") if isinstance(rec.get("file"), dict) else {}
        f_drawn, _ = shape.get_num(file_raw, "drawn")
        if f_drawn is not None:
            facts.append(Fact(fact_id=f"{bid}:drawn:file", subject_id=bid, field="drawn", value=f_drawn,
                              record_ids=[f"file:{bid}"], source="file", week=week))
        recent = [r for r in series if r["week"] is None or r["week"] >= week - int((ctx.policy.get("statement") or {}).get("weeks_wanted", 12))]
        s = signals_for(bid, recent, b.limit, b.drawn, st_id if series else desk.record_id)
        if not closed(b) and b.drawn is not None:
            s.need_path = need_path(series, b.drawn + b.waiting, week, last_week(ctx) - week + 1,
                                    int((ctx.policy.get("allocation") or {}).get("trend_weeks", 4)),
                                    float((ctx.policy.get("quarter") or {}).get("interest_week_pct", 0)),
                                    {(x.name or "").strip().lower() for x in desk.borrowers if x.name})     # those are added by the allocator
        sigs.append(s)
        visit = recall(ctx, "visits", bid)
        if visit and visit.get("week") == week - 1:
            ev = RawEvent(event_id=f"visit:{bid}:w{visit['week']}", kind="visit_note", subject_id=bid,
                          payload={"text": shape.to_text(visit.get("result"))})
            reading, cost = read_note(ev, ctx)
            notes.append(reading)
            if cost:
                costs.append(cost)
            for name, value in reading.fields.items():
                facts.append(Fact(fact_id=f"{bid}:{name}:officer", subject_id=bid, field=name, value=value,
                                  record_ids=reading.record_ids, source="notes_reader", week=week))
    remember(ctx, "pages", "all", {k: v for k, v in got["pages"].items() if k != "market"})
    if ctx.runlog:
        ctx.runlog.write_week(week, "facts.json", {"signals": [s.model_dump() for s in sigs],
                                                   "facts": [f.model_dump() for f in facts]})
    out: dict = {"desk": desk, "week": week, "pages": got["pages"], "records": got["records"],
                 "facts": facts, "signals": sigs, "notes": notes}
    if costs:
        out["costs"] = costs
    if got["problems"]:
        out["errors"] = [f"facts: {p}" for p in got["problems"]]
    return out
