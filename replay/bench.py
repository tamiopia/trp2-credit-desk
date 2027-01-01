"""Replay bench: whole quarters on the local fake desk, so every change has before and after numbers.

  python -m replay.bench --seeds 1 2 3 [--no-model]

For each seed it plays the desk and a "keep every limit" baseline on the same book, and prints the
book value, Brier score, borrowers that stopped, good customers lost and corrections by the guard.
Results are also written to runs/bench-<label>.json. The fake desk is not the real world: use it to
compare two versions of the desk, not to predict a Sim Hours score.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from credit_desk.main import play_local
from credit_desk.tools import FakeDesk

ROOT = Path(__file__).resolve().parents[1]


def baseline(seed: int) -> dict[str, Any]:
    desk = FakeDesk(seed=seed)
    for _ in range(13):
        desk.advance()
    for _ in range(13):
        desk._step_week(record=False)
    return desk.score()


def compare_overrides(results: list[dict[str, Any]], overrides: list) -> list[dict[str, Any]]:
    """Add-on (override log): did the desk's new decision match what an officer chose before?"""
    by_tick = {r["tick"]: r for r in results}
    rows = []
    for o in overrides:
        now = by_tick.get(o.tick_id, {}).get("judgments", {}).get(o.subject_id)
        rows.append({"escalation_id": o.escalation_id, "human_choice": o.human_choice, "desk_before": o.desk_decision,
                     "desk_now": now, "matches_human": now == o.human_choice})
    return rows


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--no-model", action="store_true")
    ap.add_argument("--label", default="latest")
    a = ap.parse_args(argv)
    rows = []
    for s in a.seeds:
        desk = play_local(s, not a.no_model, runs_dir=ROOT / "runs" / "bench", quiet=True)
        base = baseline(s)
        guard = ROOT / "runs" / "bench" / f"local-seed{s}{'-nomodel' if a.no_model else ''}" / "guard.jsonl"
        rows.append({"seed": s, "desk": desk["book_value"], "baseline": base["book_value"],
                     "brier": desk["brier"], "stopped": desk["stopped"], "lost_customers": desk["left"],
                     "guard_corrections": sum(1 for _ in guard.open(encoding="utf-8")) if guard.exists() else 0,
                     "in_use_end": desk["in_use"], "funds": desk["funds"]})
        print(json.dumps(rows[-1]), flush=True)
    out = ROOT / "runs" / f"bench-{a.label}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(rows, indent=1), encoding="utf-8")
    mean = lambda k: round(sum(r[k] for r in rows) / len(rows), 1)  # noqa: E731
    print(json.dumps({"mean_desk": mean("desk"), "mean_baseline": mean("baseline"), "file": str(out)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
