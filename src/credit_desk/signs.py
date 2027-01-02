"""Signs from the bank's closed files that the records show plainly, checked in code.

The model reads each borrower's whole story; these few facts don't need an opinion, and it kept giving them
middling chances. Each sign is the lesson of a closed file and cites the record that shows it:
  failing  one company pays in and is paid about the same sum most weeks; the papers it waits on aren't
           approved; or cash went out at the head office. No new money, its limit held at what is drawn.
  sound    it waits on a payer whose papers are approved, or its buyer paid an advance: carried until paid. Or a
           first small raise shows up as new spending on the business, so the rest can follow in steps.
A failing sign outweighs a sound one. Names, sectors and ids play no part. Numbers and words are in config/policy.yaml.
"""
from __future__ import annotations

import re
from typing import Any

from .facts.statement import weekly
from .memory.node import recall, remember
from .schemas import Judgment
from .state import DeskContext, DeskState


def _said(words: Any, text: str) -> bool:
    return any(re.search(w, text, re.I) for w in words or [])


def round_trip(series: list[dict[str, Any]], week: int, cfg: dict[str, Any]) -> str | None:
    """A company on both sides of the account with about the same sum in most of the recent weeks."""
    back, gap = int(cfg.get("round_trip_weeks", 8)), float(cfg.get("round_trip_gap_pct", 15)) / 100.0
    lines = [r for r in series if week - back <= r["week"] < week and r.get("who")]
    if len(lines) < back / 2:
        return None
    same: dict[str, int] = {}
    for r in lines:
        for k, paid_in in r["who"].items():
            way, _, name = k.partition(": ")
            out = r["who"].get(f"out: {name}") if way == "in" else None
            if out and paid_in and abs(out - paid_in) <= gap * max(out, paid_in):
                same[name] = same.get(name, 0) + 1
    name = max(same, key=same.get) if same else None
    return name if name and same[name] * 100 >= float(cfg.get("round_trip_most_pct", 60)) * len(lines) else None


def walk_ins_fall(series: list[dict[str, Any]], week: int, cfg: dict[str, Any]) -> bool:
    """Its walk-in sales go down a little every month, and were well under a year ago all three months: a season that
    starts, or one bad month, isn't that (the flour wholesaler's file)."""
    def month(a: int, z: int) -> float | None:
        got = [v for r in series if week - a <= r["week"] < week - z for k, v in (r.get("who") or {}).items()
               if k.startswith("in: ") and _said(cfg.get("walk_in_words"), k)]
        return sum(got) / len(got) if len(got) >= 3 else None

    now, before, earlier, year_ago = month(4, 0), month(8, 4), month(12, 8), month(56, 48)
    return bool(now and before and earlier and year_ago and now < before < earlier
                and earlier <= year_ago * float(cfg.get("walk_in_fall_to_pct", 85)) / 100.0)


def waits_on_a_payer(series: list[dict[str, Any]], week: int, cfg: dict[str, Any]) -> bool:
    """Its largest payer of the months before has all but stopped paying: its case rests on papers an officer can see."""
    def paid(a: int, z: int) -> dict[str, float]:
        got: dict[str, float] = {}
        for r in series:
            if week - a <= r["week"] < week - z:
                for k, v in (r.get("who") or {}).items():
                    if k.startswith("in: "):
                        got[k] = got.get(k, 0.0) + (v or 0.0)
        return got

    before, now = paid(12, 4), paid(4, 0)
    main = max(before, key=before.get) if before else None
    return bool(main and now and now.get(main, 0.0) * 2 <= before[main] * float(cfg.get("payer_fall_to_pct", 50)) / 100.0)


def read(bid: str, state: DeskState, ctx: DeskContext) -> dict[str, Any] | None:
    """{"kind": failing or sound, "why", "record"} or None when no sign is plain."""
    cfg, week = ctx.policy.get("signs") or {}, state.get("week", 0)
    series = weekly(((state.get("records") or {}).get(bid) or {}).get("statement"))[0]
    visit = recall(ctx, "visits", bid) or {}
    seen, shown = str(visit.get("result") or ""), f"visit:{bid}:w{visit.get('week')}"
    account = f"statement:{bid}:w{week}"
    other = round_trip(series, week, cfg)
    if other:
        return {"kind": "failing", "why": f"{other} pays in and is paid about the same sum most weeks", "record": account}
    if any(_said(cfg.get("cash_out_words"), k) for r in series if r["week"] >= 1 for k in r.get("who") or {} if k.startswith("out")):
        return {"kind": "failing", "why": "cash was withdrawn at its head office", "record": account}
    if walk_ins_fall(series, week, cfg):
        return {"kind": "failing", "why": "its walk-in sales go down a little every month", "record": account}
    papers = visit.get("papers")                    # as the small model read the note; the words below only when it couldn't
    if papers == "not_approved" or papers is None and _said(cfg.get("unapproved_words"), seen):
        return {"kind": "failing", "why": "the papers it waits to be paid on aren't all approved", "record": shown}
    if papers in ("approved", "paid") or papers is None and _said(cfg.get("approved_words"), seen):
        return {"kind": "sound", "why": "its buyer has paid an advance" if papers == "paid" else "the papers it waits to be paid on are approved", "record": shown}
    given = (recall(ctx, "first_step", bid) or {}).get("week")
    if given is not None:
        before = {k for r in series if r["week"] < given for k in r.get("who") or {}}
        names = {(b.name or "").strip().lower() for b in state["desk"].borrowers}
        new = sorted({k[5:] for r in series if r["week"] >= given for k in r.get("who") or {}
                      if k.startswith("out: ") and k not in before and k[5:].strip().lower() not in names})
        if new:
            return {"kind": "sound", "why": f"the money given went into the business: {', '.join(new)}"[:160], "record": account}
    return None


def unproven(bid: str, state: DeskState, ctx: DeskContext) -> bool:
    """It asks for money while the customer that paid it most, week after week, is going: the tile importer and the paint
    maker in the closed files looked the same until their accounts showed where the first money went."""
    cfg, week = ctx.policy.get("signs") or {}, state.get("week", 0)
    rec = (state.get("records") or {}).get(bid) or {}
    file = rec.get("file") if isinstance(rec.get("file"), dict) else {}
    if recall(ctx, "first_step", bid):
        return True
    if not float(file.get("asks_for") or 0) or kind(ctx, bid) or recall(ctx, "lots", bid):
        return False
    series = weekly(rec.get("statement"))[0]
    before = [r for r in series if r["week"] < week - 12] or [r for r in series if r["week"] < week - 8]
    now = [r for r in series if week - 4 <= r["week"] < week]
    sums: dict[str, list[float]] = {}
    for r in before:
        for k, v in (r.get("who") or {}).items():
            if k.startswith("in: ") and not _said(cfg.get("walk_in_words"), k):
                sums.setdefault(k, []).append(v or 0.0)
    regular = {k: sum(v) / len(before) for k, v in sums.items() if len(v) >= 0.8 * len(before)}
    if not regular or not now:
        return False
    main = max(regular, key=regular.get)
    paid = sum((r.get("who") or {}).get(main, 0.0) for r in now) / len(now)
    return 0 < paid <= regular[main] * float(cfg.get("customer_going_pct", 70)) / 100.0


def first_step(bid: str, state: DeskState, ctx: DeskContext, outlook: float) -> float | None:
    """The limit that gives an unproven borrower a tenth of what it asked, once. None when it isn't due: a plain sign
    already, its payer stopped at once (the officer looks at its papers first), over its limit, or already given."""
    row, file = state["desk"].row(bid), ((state.get("records") or {}).get(bid) or {}).get("file")
    asks = float((file if isinstance(file, dict) else {}).get("asks_for") or 0)
    if not asks or recall(ctx, "first_step", bid) or not unproven(bid, state, ctx) or row.weeks_over or row.waiting:
        return None
    if waits_on_a_payer(weekly(((state.get("records") or {}).get(bid) or {}).get("statement"))[0], state.get("week", 0), ctx.policy.get("signs") or {}):
        return None
    return (row.limit or 0.0) + asks * float((ctx.policy.get("signs") or {}).get("first_step_pct", 10)) / 100.0


def apply(state: DeskState, ctx: DeskContext, judgments: list[Judgment]) -> list[Judgment]:
    """The judge's answers with the plain signs put in: their chance of stopping, and no new money for the failing."""
    cfg, desk, out = ctx.policy.get("signs") or {}, state["desk"], []
    for j in judgments:
        row = desk.row(j.subject_id)
        if row is None or j.outlook_pct >= 99:
            out.append(j)
            continue
        was = recall(ctx, "signs", j.subject_id) or {}
        sign = was if was.get("kind") == "failing" and str(was.get("record")).startswith("statement:") else read(j.subject_id, state, ctx)
        remember(ctx, "signs", j.subject_id, sign or {})
        if sign and sign["kind"] == "failing":
            j = j.model_copy(update={"outlook_pct": max(j.outlook_pct, float(cfg.get("failing_outlook_pct", 95))), "decision": "hold",
                                     "proposed_limit": min(row.limit or 0.0, row.drawn or 0.0),
                                     "rationale": f"no new money: {sign['why']}. {j.rationale}"[:600],
                                     "cited_record_ids": sorted({*j.cited_record_ids, sign["record"]})})
        elif sign:
            j = j.model_copy(update={"outlook_pct": min(j.outlook_pct, float(cfg.get("sound_outlook_pct", 10))),
                                     "proposed_limit": max(j.proposed_limit or 0.0, row.limit or 0.0),
                                     "decision": "hold" if j.decision == "cut" else j.decision,
                                     "rationale": f"carried: {sign['why']}. {j.rationale}"[:600],
                                     "cited_record_ids": sorted({*j.cited_record_ids, sign["record"]})})
        out.append(j)
    return out


def kind(ctx: DeskContext, bid: str) -> str | None:
    return (recall(ctx, "signs", bid) or {}).get("kind")
