"""Judge (the main model).

Builds one case per subject that needs a decision (open discrepancies, zombie flags, ready or broken
chain steps), asks the main model, and keeps only answers that cite record ids from the case.

The decision list is not written yet (TODO from the brief), so any decision string is accepted.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any

from ..schemas import CallCost, Judgment
from ..settings import feature, load_prompt
from ..state import DeskContext, DeskState
from . import explain

BASE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["decision", "rationale", "cited_record_ids", "confidence"],
    "properties": {
        "decision": {"type": "string"},
        "rationale": {"type": "string"},
        "cited_record_ids": {"type": "array", "items": {"type": "string"}},
        "confidence": {"type": "number"},
    },
}


def build_cases(state: DeskState) -> dict[str, dict[str, Any]]:
    cases: dict[str, dict[str, Any]] = defaultdict(lambda: {"discrepancies": [], "zombies": [], "chain_steps": [], "record_ids": set()})
    for d in state.get("discrepancies", []):
        if d.status == "open":
            cases[d.subject_id]["discrepancies"].append(d.model_dump())
            cases[d.subject_id]["record_ids"].update(d.record_ids)
    for z in state.get("zombies", []):
        cases[z.subject_id]["zombies"].append(z.model_dump())
        cases[z.subject_id]["record_ids"].update(z.record_ids)
    for s in state.get("chain_steps", []):
        if s.status in ("ready", "broken"):
            cases[s.subject_id]["chain_steps"].append(s.model_dump())
    return dict(cases)


def node(state: DeskState, ctx: DeskContext) -> dict:
    cases = build_cases(state)
    if not cases:
        return {"judgments": []}
    if ctx.llm is None:
        return {"judgments": [], "errors": ["judge: no model client, cases left undecided"]}
    with_explain = feature(ctx.settings, "borrower_explanation")
    schema = explain.extend_schema(BASE_SCHEMA) if with_explain else BASE_SCHEMA
    model = ctx.settings.get("models", {}).get("judge", "groq:openai/gpt-oss-120b")
    tick_id = state["tick"].tick_id
    judgments, costs, errors = [], [], []
    for subject, case in sorted(cases.items()):
        allowed = sorted(case.pop("record_ids"))
        try:
            res = ctx.llm.complete_json(model=model, system=load_prompt("judge"),
                                        user={"subject_id": subject, "case": case, "record_ids": allowed},
                                        schema=schema, name="judgment")
        except Exception as e:
            errors.append(f"judge: {subject}: {e}")
            continue
        costs.append(CallCost(part="judge", model=res.model, tokens_in=res.tokens_in, tokens_out=res.tokens_out, cost_usd=res.cost_usd))
        cited = [r for r in res.data.get("cited_record_ids", []) if r in allowed]
        if not cited:
            errors.append(f"judge: {subject}: answer cited no record ids from the case, dropped")
            continue
        j = Judgment(judgment_id=f"{tick_id}:{subject}", subject_id=subject, decision=str(res.data.get("decision", "")),
                     rationale=str(res.data.get("rationale", "")), cited_record_ids=cited,
                     confidence=min(1.0, max(0.0, float(res.data.get("confidence", 0) or 0))))
        if with_explain:
            j.borrower_explanation = explain.clean(res.data.get("borrower_explanation", ""), allowed)
        judgments.append(j)
    out: dict[str, Any] = {"judgments": judgments}
    if costs:
        out["costs"] = costs
    if errors:
        out["errors"] = errors
    return out
