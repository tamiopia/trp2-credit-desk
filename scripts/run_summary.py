#!/usr/bin/env python3
"""Summarise one desk run from its folder (runs/<run_id>/), standard library only.

    python scripts/run_summary.py runs/<run_id>            # readable
    python scripts/run_summary.py runs/<run_id> --md       # a markdown block for runs/<run_id>/README.md

Per week: each borrower's limit sent, the decision, the outlook, whether the judge or the code
decided, guard corrections and moves held. Then outlooks beside what happened at the valuation,
the Brier score, and model cost by part. Everything comes from the run's own files.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path


def count(v) -> int:
    """Runs before Jan 1 hid token counts as if they were secrets: those count as 0."""
    return v if isinstance(v, int) else 0


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--md", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")     # Windows pipes default to cp1252
    run = Path(a.run)
    lines = [f"# Run {run.name}", ""]
    outlooks: dict[str, dict[int, float]] = defaultdict(dict)
    for wk in sorted(run.glob("week-*")):
        w = int(wk.name.split("-")[1])
        judge = {j["subject_id"]: j for j in (load(wk / "judge.json") or [])}
        sent = {s["subject_id"]: s for s in (load(wk / "scheduler.json") or []) if s["action"] == "set_limit"}
        other = [s for s in (load(wk / "scheduler.json") or []) if s["action"] != "set_limit"]
        guard = load(wk / "guard.json") or {}
        held = load(wk / "escalation.json") or []
        if not judge:
            continue
        lines.append(f"## Week {w}")
        lines.append("| Borrower | Limit sent | Decision | Outlook % | By | Reason |")
        lines.append("|---|---|---|---|---|---|")
        for b, j in sorted(judge.items()):
            s = sent.get(b, {})
            outlooks[b][w] = j["outlook_pct"]
            lines.append(f"| {b} | {s.get('amount', '')} | {j['decision']} | {j['outlook_pct']:.0f} | {j['source']} | "
                         f"{(s.get('reason') or j['rationale'])[:140].replace('|', '/')} |")
        for c in guard.get("corrections", []):
            lines.append(f"- guard {c['rule']} on {c['borrower']}: {c['before']} -> {c['after']} ({c['why']})")
        for e in held:
            lines.append(f"- held for review: {e['subject_id']} ({e['reason']})")
        for o in other:
            lines.append(f"- {o['action']} {o['subject_id']}" + (f" error: {o['error']}" if o.get("error") else ""))
        lines.append("")
    val = load(run / "valuation.json")
    if val:
        stopped = {b["borrower_id"] for b in val.get("borrowers", []) if any(x in (b.get("status") or "").lower() for x in ("stop", "closed", "default"))}
        lines.append("## Outlooks beside what happened")
        sq = []
        for b, by_w in sorted(outlooks.items()):
            hit = b in stopped
            filed = {w: p for w, p in by_w.items() if w in (2, 6, 10)}
            sq += [((p / 100) - (1 if hit else 0)) ** 2 for p in filed.values()]
            lines.append(f"- {b}: filed {filed} -> {'stopped trading' if hit else 'trading'}")
        if sq:
            lines.append(f"- Brier score over filed outlooks: {sum(sq) / len(sq):.4f}")
        lines.append("")
    cost = defaultdict(lambda: [0, 0, 0, 0.0])
    cp = run / "cost.jsonl"
    if cp.exists():
        for line in cp.read_text(encoding="utf-8").splitlines():
            c = json.loads(line)
            k = cost[c["part"]]
            k[0] += 1
            k[1] += count(c.get("tokens_in"))
            k[2] += count(c.get("tokens_out"))
            k[3] += c.get("cost_usd", 0.0)
        lines.append("## Model cost")
        for part, (n, tin, tout, usd) in sorted(cost.items()):
            lines.append(f"- {part}: {n} calls, {tin} in / {tout} out tokens, {usd:.4f} USD")
        lines.append(f"- total: {sum(v[3] for v in cost.values()):.4f} USD")
    text = "\n".join(lines)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
