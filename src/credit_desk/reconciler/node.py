"""Reconciler.

When records disagree about one figure, it settles the figure from a named record, with a reason,
and keeps the disagreement as a signal for the judge (a file far from the ledger is news).
Which record wins is set in config/policy.yaml (reconciler.trust), not in code.
"""
from __future__ import annotations

from collections import defaultdict

from ..schemas import Discrepancy
from ..state import DeskContext, DeskState

DEFAULT_TRUST = ["desk", "statement", "notes_reader", "officer", "file", "record"]
REASONS = {
    "desk": "the desk's own ledger is this week's figure",
    "statement": "the account statement is the bank's own record, week by week",
    "notes_reader": "the officer saw it this quarter",
    "officer": "the officer saw it this quarter",
    "file": "the file is the borrower's own account, often a year old",
    "record": "only record",
}


def node(state: DeskState, ctx: DeskContext) -> dict:
    if state.get("skip"):
        return {}
    trust = (ctx.policy.get("reconciler") or {}).get("trust") or DEFAULT_TRUST
    tol = float((ctx.policy.get("reconciler") or {}).get("tolerance_pct", 2.0))
    groups = defaultdict(list)
    for f in state.get("facts", []):
        groups[(f.subject_id, f.field)].append(f)
    out = []
    for (subject, field), fs in sorted(groups.items()):
        values = []
        for f in fs:
            if f.value not in values:
                values.append(f.value)
        if len(values) < 2:
            continue
        nums = [v for v in values if isinstance(v, (int, float)) and not isinstance(v, bool)]
        if len(nums) == len(values) and max(nums) > 0 and (max(nums) - min(nums)) / max(nums) * 100 <= tol:
            continue                      # within tolerance: not a disagreement
        best = min(fs, key=lambda f: trust.index(f.source) if f.source in trust else len(trust))
        ids = sorted({r for f in fs for r in f.record_ids})
        out.append(Discrepancy(discrepancy_id=f"{subject}:{field}", subject_id=subject, field=field, values=values,
                               record_ids=ids, status="resolved", settled_value=best.value,
                               trusted_record=best.record_ids[0] if best.record_ids else best.source,
                               reason=f"took {best.source}: {REASONS.get(best.source, '')}; "
                                      + ", ".join(f"{f.source}={f.value}" for f in fs)))
    if ctx.runlog:
        ctx.runlog.write_week(state.get("week", 0), "reconciler.json", [d.model_dump() for d in out])
    return {"discrepancies": out}
