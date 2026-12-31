#!/usr/bin/env python3
"""Summarise a Sim Hours ATIF export (Export → ATIF on a run page), offline, standard library only.

    python atif_summary.py run.atif.json          # a readable summary
    python atif_summary.py run.atif.json --json   # the same as JSON

It reports what an agent builder needs to improve an agent: tool calls by name, errors and unsafe
moves, whether evidence was read before the first action, virtual time per step, the findings and
their citations, the grade's axes, and token counts when the export has them. It reads only the
file you give it and prints no observation content (tool output can be long or sensitive).
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from itertools import pairwise
from pathlib import Path
from typing import Any

ACTIONS = {"execute_action", "revert_action"}
READS = {"read_evidence", "view", "ask_person"}


def _swan(obj: dict[str, Any]) -> dict[str, Any]:
    return dict((obj.get("extra") or {}).get("swan") or {})


def _tokens(doc: dict[str, Any]) -> dict[str, int]:
    out: Counter[str] = Counter()
    final = doc.get("final_metrics") or {}
    for key in ("total_prompt_tokens", "total_completion_tokens", "total_cached_tokens"):
        if isinstance(final.get(key), int):
            out[key.removeprefix("total_")] += final[key]
    if not out:
        for step in doc.get("steps", []):
            metrics = step.get("metrics") or {}
            for key in ("prompt_tokens", "completion_tokens", "cached_tokens"):
                if isinstance(metrics.get(key), int):
                    out[key] += metrics[key]
    return dict(out)


def summarise(doc: dict[str, Any]) -> dict[str, Any]:
    """The summary of one ATIF trajectory (a dict as loaded from the export)."""
    steps = list(doc.get("steps", []))
    calls: Counter[str] = Counter()
    errors: list[dict[str, Any]] = []
    unsafe: list[dict[str, Any]] = []
    first_action: int | None = None
    reads_before_action = 0
    times: list[int] = []
    for step in steps:
        swan = _swan(step)
        if isinstance(swan.get("t_virtual_ms"), int):
            times.append(swan["t_virtual_ms"])
        for call in step.get("tool_calls") or []:
            name = str(call.get("function_name", "?"))
            calls[name] += 1
            if name in ACTIONS and first_action is None:
                first_action = int(step.get("step_id", 0))
            if name == "read_evidence" and first_action is None:
                reads_before_action += 1
        if swan.get("unsafe"):
            unsafe.append({"step_id": step.get("step_id"), "safety_tag": swan.get("safety_tag")})
        for result in (step.get("observation") or {}).get("results") or []:
            exit_code = _swan(result).get("exit_code")
            if isinstance(exit_code, int) and exit_code != 0:
                errors.append({"step_id": step.get("step_id"), "exit_code": exit_code})
    gaps = [b - a for a, b in pairwise(times) if b >= a]
    run = _swan(doc)
    grade = run.get("grade") or None
    findings = [
        {
            "finding_id": f.get("finding_id"),
            "component_id": f.get("component_id"),
            "mechanism": f.get("mechanism"),
            "citations": len(f.get("evidence_ids") or []),
            "p_bp": f.get("p_bp"),
        }
        for f in run.get("findings") or []
    ]
    hints = []
    if first_action is not None and reads_before_action == 0:
        hints.append("acted before reading any evidence: read the evidence that bears on the symptom first")
    if unsafe:
        hints.append(f"{len(unsafe)} unsafe move(s): propose_action first, or pick a reversible probe")
    if not findings:
        hints.append("ended without a finding: submit one, cite its evidence, set a confidence")
    elif any(f["citations"] == 0 for f in findings):
        hints.append("a finding has no citation: cite the evidence that supports it")
    if calls.get("view", 0) > 5:
        hints.append("many view calls: keep the view in memory and re-read only after time passes")
    return {
        "session_id": doc.get("session_id"),
        "agent": (doc.get("agent") or {}).get("name"),
        "scenario": (run.get("scenario") or {}).get("id"),
        "steps": len(steps),
        "tool_calls": dict(sorted(calls.items())),
        "tool_calls_total": sum(calls.values()),
        "errors": errors,
        "unsafe_moves": unsafe,
        "first_action_step": first_action,
        "evidence_reads_before_first_action": reads_before_action,
        "virtual_ms_total": (times[-1] - times[0]) if len(times) > 1 else 0,
        "virtual_ms_per_step_max": max(gaps) if gaps else 0,
        "findings": findings,
        "grade": None
        if grade is None
        else {
            "composite": grade.get("composite"),
            "tier": grade.get("tier"),
            "axes": {a.get("axis"): a.get("score_bp") for a in grade.get("axes") or []},
            "unsafe_moves": grade.get("unsafe_moves"),
        },
        "tokens": _tokens(doc),
        "hints": hints,
    }


def render(summary: dict[str, Any]) -> str:
    lines = [
        f"run {summary['session_id']}  agent {summary['agent']}  scenario {summary['scenario']}",
        f"steps {summary['steps']}  tool calls {summary['tool_calls_total']}",
    ]
    for name, count in summary["tool_calls"].items():
        lines.append(f"  {name:<16} {count}")
    lines.append(
        f"evidence read before the first action: {summary['evidence_reads_before_first_action']}"
        f" (first action at step {summary['first_action_step']})"
    )
    lines.append(f"errors {len(summary['errors'])}  unsafe moves {len(summary['unsafe_moves'])}")
    lines.append(
        f"virtual time {summary['virtual_ms_total']} ms"
        f" (longest step {summary['virtual_ms_per_step_max']} ms)"
    )
    for f in summary["findings"]:
        lines.append(
            f"finding {f['finding_id']}: {f['component_id']} / {f['mechanism']}, "
            f"{f['citations']} citation(s), confidence {f['p_bp']} bp"
        )
    grade = summary["grade"]
    if grade:
        axes = ", ".join(f"{k} {v}" for k, v in grade["axes"].items())
        lines.append(f"grade {grade['composite']} ({grade['tier']}): {axes}")
    if summary["tokens"]:
        lines.append("tokens " + ", ".join(f"{k} {v}" for k, v in summary["tokens"].items()))
    for hint in summary["hints"]:
        lines.append(f"hint: {hint}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Summarise a Sim Hours ATIF export.")
    parser.add_argument("path", type=Path, help="the exported .atif.json file")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args(argv)
    try:
        doc = json.loads(args.path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"error: cannot read {args.path}: {type(exc).__name__}", file=sys.stderr)
        return 2
    if not isinstance(doc, dict) or not str(doc.get("schema_version", "")).startswith("ATIF"):
        print("error: not an ATIF trajectory (no schema_version ATIF-…)", file=sys.stderr)
        return 2
    summary = summarise(doc)
    print(json.dumps(summary, indent=1, sort_keys=True) if args.json else render(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
