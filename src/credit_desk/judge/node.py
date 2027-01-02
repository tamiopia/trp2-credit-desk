"""Judge (the main model), one borrower at a time.

Each borrower gets its own slice: its desk row, the signals worked out in code, its statement's
last weeks, its file (trimmed), settled disagreements, zombie flags, its chain neighbours, last
week's note from memory (without the chance it gave, so each week's is judged afresh), what the officer saw, and the handbook. The funds total and other
borrowers' raw records are kept out. The model answers in a strict schema; an answer that cites no
record id from the slice is dropped. When the model is missing or fails, the code holds the limit
(never raises) and uses the base rate for the outlook.
"""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from .. import signs
from ..forecast import YEAR
from ..memory.node import recall
from ..risk import left, squeezed, stopped as is_stopped
from ..schemas import CallCost, Judgment
from ..settings import feature, load_prompt
from ..state import DeskContext, DeskState
from . import explain

BASE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["decision", "proposed_limit", "can_repay", "outlook_pct", "visit_value", "rationale",
                 "cited_record_ids", "confidence"],
    "properties": {
        "decision": {"type": "string", "enum": ["raise", "hold", "cut"]},
        "proposed_limit": {"type": "number"},
        "can_repay": {"type": "string", "enum": ["yes", "no", "unsure"]},
        "outlook_pct": {"type": "number"},
        "visit_value": {"type": "number"},
        "rationale": {"type": "string"},
        "cited_record_ids": {"type": "array", "items": {"type": "string"}},
        "confidence": {"type": "number"},
    },
}


def _trim(obj: Any, n: int) -> str:
    s = obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False, default=str)
    return s if len(s) <= n else s[:n] + " ...(cut)"


def build_case(state: DeskState, bid: str, ctx: DeskContext) -> tuple[dict[str, Any], list[str]]:
    desk = state["desk"]
    row = desk.row(bid)
    week = state.get("week", 0)
    sig = next((s for s in state.get("signals", []) if s.subject_id == bid), None)
    rec = (state.get("records") or {}).get(bid, {})
    from ..facts.node import statement_series

    series = statement_series(rec.get("statement"))[-8:]
    links = [l for l in state.get("links", []) if l.subject_id == bid or l.other == bid]
    neigh = {}
    for l in links:
        other = l.other if l.subject_id == bid else l.subject_id
        s2 = next((s for s in state.get("signals", []) if s.subject_id == other), None)
        r2 = desk.row(other)
        if r2 or s2:
            neigh[other] = {"kind": l.kind, "limit": r2.limit if r2 else None, "drawn": r2.drawn if r2 else None,
                            "status": r2.status if r2 else None, "weeks_over": r2.weeks_over if r2 else None,
                            "inflow_trend_pct": s2.inflow_trend_pct if s2 else None}
        else:
            neigh[other] = {"kind": l.kind, "outside_party": True}
    group = next((g.members for g in state.get("groups", []) if bid in g.members), [])
    pages = state.get("pages") or {}
    visit = recall(ctx, "visits", bid)
    def read(record: Any) -> bool:          # a record that failed to read can't be cited
        return bool(record) and not (isinstance(record, dict) and record.get("error"))

    ids = [desk.record_id]
    ids += [f"statement:{bid}:w{week}"] if series else []
    ids += [f"file:{bid}"] if read(rec.get("file")) else []
    ids += [f"page:{p}" for p in ("handbook", "closed-files", "market") if read(pages.get(p))]
    most = int((ctx.settings.get("judge") or {}).get("max_record_chars", 12000))
    if visit:
        ids.append(f"visit:{bid}:w{visit.get('week')}")
    case = {
        "borrower_id": bid, "week": week, "unit": "same unit as the desk (thousand birr)",
        "desk_row": row.model_dump(exclude={"extra"}) if row else None,
        "signals": sig.model_dump() if sig else None,
        "statement_last_weeks": series or "could not be read this week",
        "same_weeks_last_year": [{"week": r["week"] + YEAR, "in": r["in"], "out": r["out"]} for r in
                                 statement_series(rec.get("statement")) if week - 4 <= r["week"] + YEAR < week + 14],
        "file": _trim(rec.get("file"), most),
        "settled_disagreements": [d.model_dump() for d in state.get("discrepancies", []) if d.subject_id == bid],
        "limit_we_cut_recently_from": squeezed(row, ctx),
        "zombie_flags": [z.reason for z in state.get("zombies", []) if z.subject_id == bid],
        "neighbours": neigh, "group_members": group,
        "last_week_note": {k: v for k, v in (recall(ctx, "notes", bid) or {}).items() if k != "outlook_pct"} or None,
        "officer_visit": {"week": visit.get("week"), "seen": _trim(visit.get("result"), most)} if visit else None,
        "officer_reading": next((n.fields for n in state.get("notes", []) if n.subject_id == bid), None),
        "handbook": _trim(pages.get("handbook"), most),
        "closed_files": _trim(pages.get("closed-files"), most),
        "market": _trim(pages.get("market"), most),
        "record_ids_you_may_cite": ids,
    }
    return case, ids


def fallback(bid: str, row: Any, zombies: list, ctx: DeskContext, week: int, why: str) -> Judgment:
    base = float((ctx.policy.get("outlook") or {}).get("base_rate_pct", 15))
    stopped = is_stopped(row)
    flags = [z for z in zombies if z.subject_id == bid]
    outlook = 99.0 if stopped else min(95.0, base + 20 * len(flags))
    limit = row.limit if row else None
    return Judgment(judgment_id=f"w{week}:{bid}", subject_id=bid, decision="hold", proposed_limit=limit,
                    outlook_pct=outlook, visit_value=0.5 if flags else 0.2,
                    rationale=f"code hold: {why}", cited_record_ids=[f"desk:w{week}"], confidence=0.3, source="fallback")


def _judge_one(state: DeskState, ctx: DeskContext, bid: str, schema: dict, model: str, with_explain: bool):
    desk = state["desk"]
    row = desk.row(bid)
    week = state.get("week", 0)
    zombies = state.get("zombies", [])
    if left(row):
        out = float((ctx.policy.get("outlook") or {}).get("left_pct", 1))
        return Judgment(judgment_id=f"w{week}:{bid}", subject_id=bid, decision="hold", proposed_limit=row.limit, outlook_pct=out,
                        rationale="code hold: it repaid and left the bank, so there is no loan that can fail",
                        cited_record_ids=[desk.record_id], confidence=0.9, source="fallback"), None, None
    if is_stopped(row):
        return fallback(bid, row, zombies, ctx, week, "the desk shows it stopped trading"), None, None
    if ctx.llm is None:
        return fallback(bid, row, zombies, ctx, week, "no model client"), None, "judge: no model client, held in code"
    case, allowed = build_case(state, bid, ctx)
    try:
        res = ctx.llm.complete_json(model=model, system=load_prompt("judge"), user=case, schema=schema, name="judgment")
    except Exception as e:
        return fallback(bid, row, zombies, ctx, week, f"model failed: {str(e)[:120]}"), None, f"judge: {bid}: {e}"
    cost = CallCost(part="judge", model=res.model, tokens_in=res.tokens_in, tokens_out=res.tokens_out, cost_usd=res.cost_usd)
    d = res.data
    cited = [r for r in d.get("cited_record_ids", []) if r in allowed]
    if not cited:
        return (fallback(bid, row, zombies, ctx, week, "model cited no record from the case"), cost,
                f"judge: {bid}: answer cited no record ids from the case, held in code")
    try:
        lim = float(d.get("proposed_limit"))
    except (TypeError, ValueError):
        lim = row.limit if row else None
    j = Judgment(judgment_id=f"w{week}:{bid}", subject_id=bid,
                 decision=d.get("decision") if d.get("decision") in ("raise", "hold", "cut") else "hold",
                 proposed_limit=max(0.0, lim) if lim is not None else None, can_repay=d.get("can_repay") if d.get("can_repay") in ("yes", "no") else "unsure",
                 outlook_pct=min(100.0, max(0.0, float(d.get("outlook_pct") or 0))),
                 visit_value=min(1.0, max(0.0, float(d.get("visit_value") or 0))),
                 rationale=str(d.get("rationale", ""))[:600], cited_record_ids=cited,
                 confidence=min(1.0, max(0.0, float(d.get("confidence") or 0))))
    if with_explain:
        j.borrower_explanation = explain.clean(d.get("borrower_explanation", ""), allowed)
    return j, cost, None


def judge_again(state: DeskState, ctx: DeskContext, bid: str):
    """(judgment, cost, error) for one borrower, with what is known of it by now."""
    with_explain = feature(ctx.settings, "borrower_explanation")
    return _judge_one(state, ctx, bid, explain.extend_schema(BASE_SCHEMA) if with_explain else BASE_SCHEMA,
                      ctx.settings.get("models", {}).get("judge", "groq:openai/gpt-oss-120b"), with_explain)


def node(state: DeskState, ctx: DeskContext) -> dict:
    if state.get("skip") or not state.get("desk"):
        return {"judgments": []}
    with_explain = feature(ctx.settings, "borrower_explanation")
    schema = explain.extend_schema(BASE_SCHEMA) if with_explain else BASE_SCHEMA
    model = ctx.settings.get("models", {}).get("judge", "groq:openai/gpt-oss-120b")
    bids = [b.borrower_id for b in state["desk"].borrowers]
    workers = int((ctx.settings.get("llm") or {}).get("parallel", 4))
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        results = list(pool.map(lambda b: _judge_one(state, ctx, b, schema, model, with_explain), bids))
    judgments = signs.apply(state, ctx, [r[0] for r in results])
    costs = [r[1] for r in results if r[1]]
    errors = [r[2] for r in results if r[2]]
    if ctx.runlog:
        ctx.runlog.write_week(state.get("week", 0), "judge.json", [j.model_dump() for j in judgments])
    out: dict[str, Any] = {"judgments": judgments}
    if costs:
        out["costs"] = costs
    if errors:
        out["errors"] = errors
    return out
