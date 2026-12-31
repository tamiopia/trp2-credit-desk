"""The whole desk: the graph compiles, runs a tick end to end, and the add-ons change nothing when off."""
from __future__ import annotations

from pathlib import Path

from langgraph.store.memory import InMemoryStore

from credit_desk.graph import ORDER, build_graph, make_context, run_tick
from credit_desk.main import load_ticks
from replay.bench import run_case

ROOT = Path(__file__).resolve().parents[1]
CASE = ROOT / "replay" / "cases" / "two-records-disagree.json"


def test_graph_compiles_with_every_part_in_order(ctx):
    app = build_graph(ctx)
    nodes = [n for n in app.get_graph().nodes if not n.startswith("__")]
    assert nodes == [name for name, _ in ORDER]
    assert nodes.index("guard") + 1 == nodes.index("escalation")


def test_empty_tick_runs(ctx):
    out = run_tick(build_graph(ctx), load_ticks(ROOT / "replay/cases/empty-tick.json")[0])
    assert out["scheduled"] == [] and out["errors"] == []


def test_case_runs_without_a_model(ctx):
    out = run_tick(build_graph(ctx), load_ticks(CASE)[0])
    assert [e.event_id for e in out["events"]] == ["rec-1", "rec-2"]
    assert len(out["discrepancies"]) == 1
    assert out["errors"] == ["judge: no model client, cases left undecided"]


def _run_with(settings, fake_llm, override_log, explain):
    s = {**settings, "features": {"override_log": override_log, "borrower_explanation": explain}}
    llm = fake_llm([{"decision": "review", "rationale": "", "cited_record_ids": ["rec-1"], "confidence": 0.8}])
    ctx = make_context(s, store=InMemoryStore(), llm=llm)
    out = run_tick(build_graph(ctx), load_ticks(CASE)[0])
    return out, llm


def test_addons_off_leave_core_path_unchanged(settings, fake_llm):
    out, llm = _run_with(settings, fake_llm, False, False)
    assert "overrides" not in out
    assert all(j.borrower_explanation is None for j in out["judgments"])
    assert "borrower_explanation" not in llm.calls[0]["schema"]["properties"]
    assert [(a.subject_id, a.action) for a in out["scheduled"]] == [("S1", "review")]


def test_bench_runs_a_case():
    res = run_case(CASE)
    assert res[0]["tick"] == "t1" and res[0]["scheduled"] == []
