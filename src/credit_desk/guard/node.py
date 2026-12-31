"""Guard.

Checks every allocation against config/policy.yaml before anything is scheduled. A verdict can
allow it, block it, or send it to a person (needs_human), with the rule ids that decided.

STUB: no rules are written yet, so every allocation is allowed. TODO: rule checks from the brief.
"""
from __future__ import annotations

from ..schemas import GuardVerdict
from ..state import DeskContext, DeskState


def node(state: DeskState, ctx: DeskContext) -> dict:
    rules = ctx.policy.get("rules") or []
    out = []
    for a in state.get("allocations", []):
        # TODO: evaluate `rules` here. Until then nothing is blocked.
        out.append(GuardVerdict(subject_id=a.subject_id, action=a.action, judgment_id=a.judgment_id,
                                allowed=True, needs_human=False, rule_ids=[],
                                reason="no rules written yet" if not rules else ""))
    return {"verdicts": out}
