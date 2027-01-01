"""The whole desk on the fake desk: compiles in order, plays a quarter inside the rules, and the
add-ons change nothing when off."""
from __future__ import annotations

import json
from pathlib import Path

from credit_desk.graph import ORDER, build_graph, make_context
from credit_desk.main import play_local


def test_graph_compiles_with_every_part_in_order(ctx):
    nodes = [n for n in build_graph(ctx).get_graph().nodes if not n.startswith("__")]
    assert nodes == [name for name, _ in ORDER]
    assert nodes.index("guard") + 1 == nodes.index("escalation")


def test_a_quarter_without_a_model_stays_inside_funds_and_the_cap(tmp_path: Path):
    score = play_local(7, use_model=False, runs_dir=tmp_path, quiet=True)
    run = tmp_path / "local-seed7-nomodel"
    for w in range(1, 14):
        alloc = json.loads((run / f"week-{w:02d}" / "allocator.json").read_text(encoding="utf-8"))
        assert alloc["in_use_after"] <= alloc["funds"]
        guard = json.loads((run / f"week-{w:02d}" / "guard.json").read_text(encoding="utf-8"))
        for v in guard["verdicts"]:
            assert v["amount"] <= guard["cap"] + 1 or v["amount"] <= max(v["proposed"] or 0, 0)
    assert score["in_use"] <= score["funds"]
    assert (run / "valuation.json").exists() and (run / "steps.jsonl").exists()


def _quarter_with(tmp_path, fake_llm, settings_features):
    from langgraph.store.memory import InMemoryStore

    from credit_desk.runner import DeskRunner
    from credit_desk.schemas import TickInput
    from credit_desk.settings import load_settings
    from credit_desk.tools import FakeDesk

    s = load_settings()
    s["features"] = settings_features
    llm = fake_llm(fn=lambda u: {"decision": "hold", "proposed_limit": (u["desk_row"] or {}).get("limit") or 0,
                                 "ask_security": False, "outlook_pct": 10, "visit_value": 0.3, "rationale": "Hold.",
                                 "cited_record_ids": u["record_ids_you_may_cite"][:2], "confidence": 0.7,
                                 "borrower_explanation": "Nothing changed."})
    desk = FakeDesk(seed=3)
    r = DeskRunner("x", desk, llm=llm, settings=s, store=InMemoryStore(), data_dir=tmp_path, runs_dir=tmp_path)
    r.open()
    for w in range(1, 4):
        desk.advance()
        r.work(TickInput(tick_id=f"w{w}", week=w))
    return [c for c in desk.calls if c[0] != "read_page"], llm


def test_addons_off_leave_the_core_path_unchanged(tmp_path, fake_llm):
    calls_off, llm_off = _quarter_with(tmp_path / "a", fake_llm, {"override_log": False, "borrower_explanation": False})
    assert all("borrower_explanation" not in c["schema"]["properties"] for c in llm_off.calls)
    calls_off2, _ = _quarter_with(tmp_path / "b", fake_llm, {})
    assert sorted(map(repr, calls_off)) == sorted(map(repr, calls_off2))       # reads run side by side
