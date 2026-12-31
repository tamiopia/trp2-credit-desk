from conftest import ev, tick

from credit_desk.facts import node
from credit_desk.facts.notes_reader import read_note


def test_record_fields_become_facts_with_record_ids(ctx):
    out = node({"tick": tick(), "events": [ev("r1", fields={"status": "active"})]}, ctx)
    assert len(out["facts"]) == 1
    f = out["facts"][0]
    assert (f.subject_id, f.field, f.value, f.record_ids) == ("S1", "status", "active", ["r1"])


def test_notes_reader_makes_no_call_while_fields_are_empty(ctx, fake_llm):
    ctx.llm = fake_llm()
    reading, cost = read_note(ev("n1", kind="visit_note", text="hello"), ctx)
    assert reading.fields == {} and cost is None and ctx.llm.calls == []


def test_notes_reader_keeps_only_fixed_fields_and_given_ids(ctx, fake_llm):
    ctx.llm = fake_llm([{"fields": {"visited": True, "mood": "bad"}, "record_ids": ["n1", "made-up"]}])
    reading, cost = read_note(ev("n1", kind="visit_note", text="x"), ctx, fields=["visited"])
    assert reading.fields == {"visited": True}
    assert reading.record_ids == ["n1"]
    assert cost is not None and cost.part == "notes_reader"
