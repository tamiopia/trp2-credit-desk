"""The trace reviewer: reads, flags and drafts; a person approves; the bench decides; the desk is untouched."""
import json
from types import SimpleNamespace as NS

import pytest

from credit_desk.reviewer import approve, review
from credit_desk.reviewer.review import config_with, from_files, main
from credit_desk.settings import CONFIG_DIR, load_policy

FIX = {"failure": 1, "cause": "c", "change": "read fewer weeks", "where": "facts", "setting": "statement.weeks_back",
       "value": 8, "how_to_check": "t"}


def _run(tmp_path, weeks=13):
    run = tmp_path / "run-1"
    run.mkdir()
    steps = [{"t": 1e9, "node": "open_desk_failed", "error": "no answer"}]
    for w in range(1, weeks + 1):
        steps += [{"t": 1e9, "node": "intake", "week": w, "final": False},
                  *[{"t": 1e9, "node": "tool", "tool": "read", "ok": False, "error": f"B0{b}: refused"} for b in (1, 2)],
                  {"t": 1e9, "node": "tick_done", "errors": ["facts: repeats"]}]
    (run / "steps.jsonl").write_text("\n".join(map(json.dumps, steps)), encoding="utf-8")
    return run


def _config():
    return {p: p.read_bytes() for p in CONFIG_DIR.rglob("*") if p.is_file()}


def test_failures_are_grouped_without_borrower_ids_and_unfinished_weeks_come_first(tmp_path, settings, fake_llm):
    llm = fake_llm([FIX])
    r = review(_run(tmp_path, weeks=11), settings, llm, run_bench=lambda *a: 100.0)
    assert r["failures"][0]["weeks"] == [12, 13]
    assert r["failures"][1] == {"part": "read", "error": "#: refused", "count": 22, "weeks": list(range(1, 12))}
    assert r["status"] == "waiting for approval" and "B0" not in json.dumps(llm.calls[0]["user"])


def test_a_clean_run_needs_no_model(tmp_path, settings):
    run = tmp_path / "ok"
    run.mkdir()
    (run / "steps.jsonl").write_text("\n".join(json.dumps(s) for w in range(1, 14) for s in (
        {"t": 1e9, "node": "intake", "week": w}, {"t": 1e9, "node": "tick_done"})), encoding="utf-8")
    assert review(run, settings, None)["status"] == "nothing to fix"


@pytest.mark.parametrize("after,word", [(100.0, "passed"), (99.0, "worse")])
def test_the_bench_runs_only_after_approval_and_the_desk_config_never_changes(tmp_path, settings, fake_llm, after, word):
    run, before, tried = _run(tmp_path), _config(), []

    def bench(label, seeds, conf=None):
        if conf:
            import yaml
            tried.append(yaml.safe_load((conf / "policy.yaml").read_text(encoding="utf-8"))["statement"]["weeks_back"])
        return after if conf else 100.0

    review(run, settings, fake_llm([FIX]), run_bench=bench)
    assert tried == []                                  # drafted, not tried: nobody has approved it
    with pytest.raises(ValueError):
        approve(run, " ", settings, run_bench=bench)
    r = approve(run, "a person", settings, run_bench=bench)
    assert tried == [8] and word in r["status"] and r["approved_by"] == "a person"
    assert _config() == before
    with pytest.raises(ValueError):                     # one approval, one fix
        approve(run, "a person", settings, run_bench=bench)


def test_a_setting_the_policy_does_not_have_is_left_to_a_person(tmp_path, settings, fake_llm):
    r = review(_run(tmp_path), settings, fake_llm([{**FIX, "setting": "features.trace_reviewer"}]), run_bench=lambda *a: 1.0)
    assert r["fix"]["setting"] is None and "make it by hand" in (tmp_path / "run-1" / "REVIEW.md").read_text(encoding="utf-8")


def test_only_the_one_number_changes_in_the_copy(tmp_path):
    import yaml
    new = yaml.safe_load((config_with("statement.weeks_back", 8, tmp_path) / "policy.yaml").read_text(encoding="utf-8"))
    want = load_policy()
    want["statement"]["weeks_back"] = 8
    assert new == want


def test_langfuse_pages_give_the_same_weeks_and_failures_as_the_files(tmp_path, settings, fake_llm):
    run = _run(tmp_path, weeks=2)
    rows = [{"traceId": "b", "name": "week 2", "level": "DEFAULT"},
            {"traceId": "b", "name": "read", "level": "ERROR", "statusMessage": "B01: refused"}]
    pages = {None: NS(data=rows, meta=NS(cursor="x")),
             "x": NS(data=[{"traceId": "a", "name": "week 1", "level": "DEFAULT"}], meta=NS(cursor=None))}
    asked = []

    def get_many(**kw):
        asked.append(json.loads(kw["filter"]))
        return pages[kw["cursor"]]

    r = review(run, settings, fake_llm([FIX]), api=NS(observations_v_2=NS(get_many=get_many)), run_bench=lambda *a: 1.0)
    assert r["source"] == "Langfuse" and r["weeks_finished"] == [1, 2] and asked[0][0]["value"] == "run-1"
    assert r["failures"][1] == {"part": "read", "error": "#: refused", "count": 1, "weeks": [2]}


def test_the_weeks_trace_carries_the_run_id_and_the_failures(tmp_path, settings, monkeypatch):
    """Through the real Langfuse library, with the spans caught in memory instead of sent."""
    from langfuse import Langfuse
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

    from credit_desk.tracing import Tracer

    mem, provider = InMemorySpanExporter(), TracerProvider()
    tracer = Tracer({"tracing": {"enabled": False}})
    tracer._lf = Langfuse(public_key="pk-test", secret_key="sk-test", host="http://127.0.0.1:9", tracer_provider=provider)
    provider.add_span_processor(SimpleSpanProcessor(mem))
    failed = [("read", "refused")]
    with tracer.week("run-1", 3, failed):
        with tracer.span("facts"):
            pass
    spans = {s.name: s for s in mem.get_finished_spans()}
    assert set(spans) == {"week 3", "facts", "read"} and len({s.context.trace_id for s in spans.values()}) == 1
    assert all(s.attributes["session.id"] == "run-1" for s in spans.values())
    assert spans["read"].attributes["langfuse.observation.level"] == "ERROR" and failed == []


def test_off_by_default_and_nothing_is_written(tmp_path, capsys):
    run = _run(tmp_path)
    assert main(str(run)) == 1 and "off" in capsys.readouterr().out
    assert [p.name for p in run.iterdir()] == ["steps.jsonl"]


def test_a_run_folder_written_with_the_add_on_reads_back(tmp_path, settings):
    from langgraph.store.memory import InMemoryStore

    from credit_desk.runner import DeskRunner
    from credit_desk.schemas import TickInput
    from credit_desk.tools import FakeDesk

    settings["features"]["trace_reviewer"] = True
    desk = FakeDesk(seed=1)
    r = DeskRunner("r", desk, llm=None, settings=settings, store=InMemoryStore(), data_dir=tmp_path, runs_dir=tmp_path)
    r.open()
    desk.advance()
    r.work(TickInput(tick_id="w1", week=1))
    assert from_files(tmp_path / "r")[0] == {1}


def test_the_model_sees_what_a_failed_call_sent_beside_what_the_tool_requires(tmp_path, settings, fake_llm):
    run, llm = _run(tmp_path), fake_llm([FIX])
    with (run / "steps.jsonl").open("a", encoding="utf-8") as f:
        f.write("\n" + json.dumps({"t": 1e9, "node": "tool", "tool": "get", "args": {"borrower": "B01"}, "ok": False, "error": "bad args"}))
    (run / "tools-list.json").write_text(json.dumps({"get": {"required": ["borrower", "week"]}}), encoding="utf-8")
    review(run, settings, llm, run_bench=lambda *a: 1.0)
    asked = llm.calls[0]["user"]
    assert asked["fields_each_tool_requires"] == {"get": ["borrower", "week"]}
    assert any(f["error"] == "sent (borrower): bad args" for f in asked["failures"]) and "B01" not in json.dumps(asked)


def test_missing_weeks_with_no_error_get_no_guessed_fix(tmp_path, settings, fake_llm):
    run, llm = tmp_path / "silent", fake_llm([FIX])
    run.mkdir()
    (run / "steps.jsonl").write_text(json.dumps({"t": 1e9, "node": "tool", "ok": True}), encoding="utf-8")
    r = review(run, settings, llm)
    assert r["fix"] is None and llm.calls == [] and "outside the traces" in r["status"]
