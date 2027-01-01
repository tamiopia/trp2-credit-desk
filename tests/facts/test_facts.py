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
    rows = statement_series(d.call("read_statement", borrower="B01", from_week=-7, to_week=0))
    assert len(rows) == 8 and all(r["in"] is not None and r["drawn"] is not None for r in rows)


def test_notes_reader_keeps_only_fixed_fields_and_given_ids(ctx, fake_llm):
    ctx.llm = fake_llm([{"fields": {"trading_normally": False, "mood": "bad"}, "record_ids": ["n1", "made-up"]}])
    reading, cost = read_note(ev("n1", kind="visit_note", text="x"), ctx)
    assert reading.fields == {"trading_normally": False}
    assert reading.record_ids == ["n1"] and cost.part == "notes_reader"


def test_notes_reader_without_model_makes_no_call(ctx):
    reading, cost = read_note(ev("n1", kind="visit_note", text="x"), ctx)
    assert reading.fields == {} and cost is None


def _wrapped(response, status="ok"):
    return {"ok": True, "data": {"status": status, "replayed": False, "response": response, "tool": "t"}, "error": None, "grade": None}


def test_the_runs_own_answer_shape_gives_week_funds_cap_and_group(ctx):
    """The envelope and field names of the first practice run, with made-up borrowers and figures."""
    from conftest import tick
    from credit_desk.chains import node as chains_node
    from credit_desk.facts.node import node as facts_node
    from credit_desk.guard.node import cap_amount
    from credit_desk.tools import DeskTools

    rows = [{"id": f"B0{i}", "name": f"Shop {i}", "limit": 1000, "drawn": 900, "weeks_over_limit": 0, "security": "none",
             "group": g, "status": "trading"} for i, g in ((1, ""), (2, "X family"), (3, "X family"))]
    answers = {
        "credit_read_desk": {"borrowers": rows, "events": [], "funds": 2900, "one_borrower_or_group_limit": 1500, "open": True,
                             "unallocated": -100, "week": 4},
        "credit_read_page": {"text": "Each open limit uses the funds of the desk."},
        "credit_read_statement": {"rows": []},
    }
    tools = DeskTools("http://127.0.0.1:1/mcp", "t")
    tools.client.call = lambda name, args, **kw: _wrapped(answers.get(name) or next(r for r in rows if r["id"] == args["borrower"]))
    ctx.tools = tools
    out = facts_node({"tick": tick("t", 2)}, ctx)
    d = out["desk"]
    assert (out["week"], d.week, d.funds, d.record_id) == (4, 4, 2900, "desk:w4")
    assert cap_amount(d, ctx.policy)[0] == 1500
    assert [g.members for g in chains_node(out, ctx)["groups"]] == [["B02", "B03"]]


def test_a_refused_move_is_an_error_and_is_sent_once():
    from credit_desk.tools import DeskTools
    from credit_desk.tools.mcp import McpError

    tools, sent = DeskTools("http://127.0.0.1:1/mcp", "t"), []
    tools.client.call = lambda name, args, **kw: sent.append(name) or _wrapped({"error": "file_closed"}, status="error")
    for logical, kw in (("set_limit", {"borrower": "B01", "limit": 5, "reason": "r"}), ("read_file", {"borrower": "B01"})):
        sent.clear()
        with pytest.raises(McpError, match="file_closed"):
            tools.call(logical, **kw)
        assert len(sent) == 1


def test_reads_that_stay_refused_show_in_the_week(ctx):
    """Practice run 01a2d239: 120 reads were refused and the log said 0 errors."""
    from conftest import tick
    from credit_desk.facts.node import node as facts_node

    from credit_desk.tools.mcp import McpError

    def refuse(**_):
        raise McpError("read_statement: refused: records_closed", code="records_closed")
    ctx.tools = FakeDesk(seed=2)
    ctx.tools._t_read_statement = refuse
    ctx.tools.advance()
    out = facts_node({"tick": tick("t", 1)}, ctx)
    assert out["errors"] == ["facts: read_statement failed 10 of 10: records_closed"]


@pytest.mark.parametrize("refusals,ready_for,works", [(3, 5, True), (10 ** 6, 0.05, False)])
def test_week_1_waits_for_the_books_to_open_but_not_forever(refusals, ready_for, works):
    """Practice run 01a2d2a4: the books answered desk_not_open once and week 1 was lost."""
    from credit_desk.facts.reader import read_week
    from credit_desk.tools.mcp import McpError

    d, left, reopened = FakeDesk(seed=2), [refusals], []
    d.advance()
    plain = d.call

    def call(logical, **kw):
        if logical == "read_desk" and left[0]:
            left[0] -= 1
            raise McpError("read_desk: refused: desk_not_open", code="desk_not_open")
        return plain(logical, **kw)
    d.call = call
    go = lambda: read_week(d, None, 1, None, ready_for_s=ready_for, wait_s=0.01, reopen=lambda: reopened.append(1))  # noqa: E731
    if works:
        assert len(go()["desk"].borrowers) == 10 and len(reopened) == refusals
    else:
        with pytest.raises(McpError, match="desk_not_open"):
            go()


def test_a_401_while_waiting_is_never_tried_again():
    from credit_desk.facts.reader import read_week
    from credit_desk.tools.mcp import Unauthorized

    calls = []

    class Over:
        def call(self, logical, **kw):
            calls.append(logical)
            raise Unauthorized("over")
    with pytest.raises(Unauthorized):
        read_week(Over(), None, 1, None, ready_for_s=5, wait_s=0.01)
    assert calls == ["read_desk"]
