import pytest

from conftest import ev
from credit_desk.facts.node import statement_series
from credit_desk.facts.notes_reader import read_note
from credit_desk.facts.reader import parse_desk
from credit_desk.tools import FakeDesk


@pytest.mark.parametrize("style", ["a", "b"])
def test_desk_and_statement_read_by_shape_in_two_spellings(style):
    d = FakeDesk(seed=2, key_style=style)
    d.advance()
    snap = parse_desk(d.call("read_desk"))
    assert len(snap.borrowers) == 10 and snap.funds == d.funds and snap.week == 1
    assert all(b.limit and b.drawn is not None for b in snap.borrowers)
    rows = statement_series(d.call("read_statement", borrower="B01", from_week=-11, to_week=0))
    assert len(rows) == 9 and all(r["in"] is not None and r["drawn"] is not None for r in rows)


def test_notes_reader_keeps_only_fixed_fields_and_given_ids(ctx, fake_llm):
    ctx.llm = fake_llm([{"fields": {"trading_normally": False, "mood": "bad"}, "record_ids": ["n1", "made-up"]}])
    reading, cost = read_note(ev("n1", kind="visit_note", text="x"), ctx)
    assert reading.fields == {"trading_normally": False}
    assert reading.record_ids == ["n1"] and cost.part == "notes_reader"


def test_notes_reader_without_model_makes_no_call(ctx):
    reading, cost = read_note(ev("n1", kind="visit_note", text="x"), ctx)
    assert reading.fields == {} and cost is None
