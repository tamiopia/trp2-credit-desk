import pytest

from credit_desk.facts.node import node as facts_node
from credit_desk.preflight import SAMPLE
from credit_desk.tools import DeskTools, FakeDesk, map_args
from credit_desk.tools.fake_desk import SCHEMAS, misfits
from credit_desk.tools.mcp import McpError, Unauthorized


def test_args_follow_the_tools_own_schema():
    schema = {"properties": {"borrower_id": {"type": "string"}, "new_limit": {"type": "number"}, "note": {"type": "string"}}}
    assert map_args(schema, {"borrower": "B04", "limit": 5400, "reason": "steady", "idempotency_key": "k"}) == \
        {"borrower_id": "B04", "new_limit": 5400, "note": "steady"}


def test_outlooks_take_the_array_shape_the_schema_asks_for():
    schema = {"properties": {"outlooks": {"type": "array", "items": {"properties": {"borrower": {}, "chance": {"type": "integer"}}}}}}
    assert map_args(schema, {"chances": {"B01": 12.4, "B02": 80}}) == \
        {"outlooks": [{"borrower": "B01", "chance": 12}, {"borrower": "B02", "chance": 80}]}


def test_unknown_schema_passes_logical_names():
    assert map_args(None, {"borrower": "B01", "idempotency_key": "k"}) == {"borrower": "B01"}


def test_weeks_stay_inside_the_range_the_tool_allows():
    args = map_args(SCHEMAS["read_statement"], {"borrower": "B01", "from_week": -80, "to_week": 20})
    assert args == {"borrower": "B01", "from_week": -59, "to_week": 13}


def test_every_call_fits_the_first_runs_argument_shapes():
    for logical, sample in SAMPLE.items():
        assert misfits(SCHEMAS[logical], map_args(SCHEMAS[logical], sample)) == [], logical


def test_the_fake_desk_rejects_a_call_the_run_would_reject():
    with pytest.raises(McpError, match="from_week is missing"):
        FakeDesk(seed=1).call("read_statement", borrower="B01")


def test_each_borrowers_history_is_read_up_to_the_last_closed_week(ctx):
    from conftest import tick

    ctx.tools = FakeDesk(seed=2)
    ctx.tools.advance()
    out = facts_node({"tick": tick("t", 1)}, ctx)
    assert all(s.weeks_seen == 9 and s.inflow_trend_pct is not None for s in out["signals"])
    spans = {(k["from_week"], k["to_week"]) for n, k in ctx.tools.calls if n == "read_statement"}
    assert spans == {(-11, 0)}


@pytest.mark.parametrize("code,tries,error", [("invalid_args", 1, McpError), ("run_ended", 1, Unauthorized), (None, 3, McpError)])
def test_a_refused_call_is_not_sent_again_and_a_lost_one_is(monkeypatch, code, tries, error):
    monkeypatch.setattr("credit_desk.tools.node.time.sleep", lambda s: None)
    tools, sent = DeskTools("http://127.0.0.1:1/mcp", "t"), []

    def refuse(name, args):
        sent.append(name)
        raise McpError("no", code=code)
    tools.client.call = refuse
    with pytest.raises(error):
        tools.call("read_desk")
    assert len(sent) == tries and tools.stopped is (code == "run_ended")
