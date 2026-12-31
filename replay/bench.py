"""Replay bench: rerun saved ticks through the desk and compare runs.

  python -m replay.bench replay/cases/empty-tick.json

Each case file is {"ticks": [...]} (see cases/). The bench prints, per tick, what the desk
scheduled and escalated, so two versions of the desk can be compared on the same input.

With the override log add-on, compare_overrides() checks the desk's new decisions against what
officers chose earlier, to show whether the desk is getting closer to the humans.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from credit_desk.graph import build_graph, make_context, run_tick
from credit_desk.main import load_ticks
from credit_desk.schemas import OverrideRecord


def run_case(path: str | Path, ctx=None) -> list[dict[str, Any]]:
    ctx = ctx or make_context(llm=None)
    app = build_graph(ctx)
    ledger, results = [], []
    for tick in load_ticks(path):
        out = run_tick(app, tick, ledger)
        ledger = out.get("ledger", [])
        results.append({
            "tick": tick.tick_id,
            "judgments": {j.subject_id: j.decision for j in out.get("judgments", [])},
            "scheduled": sorted((a.subject_id, a.action) for a in out.get("scheduled", [])),
            "escalated": sorted((e.subject_id, e.action) for e in out.get("escalations", [])),
            "errors": out.get("errors", []),
        })
    return results


def compare_overrides(results: list[dict[str, Any]], overrides: list[OverrideRecord]) -> list[dict[str, Any]]:
    by_tick = {r["tick"]: r for r in results}
    rows = []
    for o in overrides:
        now = by_tick.get(o.tick_id, {}).get("judgments", {}).get(o.subject_id)
        rows.append({"escalation_id": o.escalation_id, "human_choice": o.human_choice,
                     "desk_before": o.desk_decision, "desk_now": now, "matches_human": now == o.human_choice})
    return rows


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print("usage: python -m replay.bench CASE.json [CASE.json ...]")
        return 1
    for path in argv:
        print(json.dumps({"case": path, "results": run_case(path)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
