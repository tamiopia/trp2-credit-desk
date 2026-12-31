"""Reconciler.

Finds facts about the same subject and field that disagree, and records each as a discrepancy with
every record id involved. It decides nothing: the judge does.
"""
from __future__ import annotations

from collections import defaultdict

from ..schemas import Discrepancy
from ..state import DeskContext, DeskState


def node(state: DeskState, ctx: DeskContext) -> dict:
    groups = defaultdict(list)
    for f in state.get("facts", []):
        groups[(f.subject_id, f.field)].append(f)
    out = []
    for (subject, field), fs in sorted(groups.items()):
        values = []
        for f in fs:
            if f.value not in values:
                values.append(f.value)
        if len(values) > 1:
            ids = sorted({r for f in fs for r in f.record_ids})
            out.append(Discrepancy(discrepancy_id=f"{subject}:{field}", subject_id=subject, field=field,
                                   values=values, record_ids=ids))
    # TODO: tolerance rules (rounding, date formats) once the world's data is known.
    return {"discrepancies": out}
