import http.client
import threading
import time

import pytest

from credit_desk.facts.node import node as facts_node
from credit_desk.facts.reader import read_week
from credit_desk.preflight import SAMPLE
from credit_desk.tools import DeskTools, FakeDesk, map_args
from credit_desk.tools.fake_desk import SCHEMAS, misfits
from credit_desk.tools.mcp import KeepAlive, McpError, Unauthorized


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
    assert max(b for _, b in spans) == 0 and all(b - a < 8 for a, b in spans) and "errors" not in out


@pytest.mark.parametrize("code,tries,error", [("invalid_args", 1, McpError), ("run_ended", 1, Unauthorized), (None, 3, McpError)])
def test_a_refused_call_is_not_sent_again_and_a_lost_one_is(monkeypatch, code, tries, error):
    monkeypatch.setattr("credit_desk.tools.node.time.sleep", lambda s: None)
    tools, sent = DeskTools("http://127.0.0.1:1/mcp", "t"), []

    def refuse(name, args, **kw):
        sent.append(name)
        raise McpError("no", code=code)
    tools.client.call = refuse
    with pytest.raises(error):
        tools.call("read_desk")
    assert len(sent) == tries and tools.stopped is (code == "run_ended")


def test_records_are_read_a_few_at_once_and_stay_with_their_borrower():
    desk, lock, now, most = FakeDesk(seed=2), threading.Lock(), [0], [0]
    desk.advance()
    plain = desk.call

    def slow(logical, **kw):
        with lock:
            now[0] += 1
            most[0] = max(most[0], now[0])
        time.sleep(0.01)
        try:
            return plain(logical, **kw)
        finally:
            with lock:
                now[0] -= 1
    desk.call = slow
    got = read_week(desk, None, 1, None, parallel=5)
    assert most[0] == 5
    assert all(r["file"]["borrower"] == b and all(x["borrower"] == b for x in r["statement"]["answers"]) for b, r in got["records"].items())
    assert set(got["pages"]) == {"handbook", "closed-files", "market"}


class Dropped:
    """A kept-open connection the server closes just as the call goes out."""
    sock = type("S", (), {"settimeout": lambda self, t: None})()

    def request(self, *a, **k):
        raise http.client.RemoteDisconnected("gone")

    def close(self):
        pass


def test_a_write_is_not_sent_again_when_its_connection_drops(monkeypatch):
    conns = KeepAlive("http://127.0.0.1:1/mcp")
    opened = []
    monkeypatch.setattr(conns, "_take", Dropped)
    monkeypatch.setattr(conns, "_open", lambda t: opened.append(1) or Dropped())
    for resend, new in ((False, 0), (True, 1)):
        opened.clear()
        with pytest.raises(http.client.RemoteDisconnected):
            conns.post(b"{}", {}, 1.0, resend)
        assert len(opened) == new


def test_only_reads_may_be_resent():
    tools, flags = DeskTools("http://127.0.0.1:1/mcp", "t"), {}
    tools.client.call = lambda name, args, resend: flags.update({name: resend}) or {}
    for logical, sample in SAMPLE.items():
        tools.call(logical, **sample)
    assert {n for n, again in flags.items() if again} == {"credit_read_desk", "credit_read_file", "credit_read_statement", "credit_read_page"}


@pytest.mark.parametrize("answer", [McpError("timed out"), {"text": "", "error": None}, {"error": "busy"}])
def test_every_page_is_read_every_week_and_a_failed_read_keeps_the_last_good_copy(answer):
    desk = FakeDesk(seed=2)
    plain, steps = desk.call, []
    have = {"handbook": {"text": "old rules", "error": None}, "closed-files": {"text": "old files", "error": None}}

    def call(logical, **kw):
        if kw.get("page") == "closed-files":
            desk.calls.append((logical, kw))
            if isinstance(answer, Exception):
                raise answer
            return answer
        return plain(logical, **kw)
    desk.call = call
    log = type("Log", (), {"step": lambda self, name, **kw: steps.append((name, kw.get("page"))), "write_week": lambda self, *a: None})()
    got = read_week(desk, log, 1, have)
    assert sorted(k["page"] for n, k in desk.calls if n == "read_page") == ["closed-files", "handbook", "market"]
    assert "Funds in use" in got["pages"]["handbook"]["text"] and got["pages"]["closed-files"]["text"] == "old files"
    assert steps == [("page_changed", "handbook")]


def test_outlooks_keyed_by_borrower_go_out_as_whole_percents():
    args = map_args(SCHEMAS["file_outlook"], {"chances": {"B01": 12.4, "B02": 40.0, "B03": 100.0}})
    assert args == {"chances": {"B01": 12, "B02": 40, "B03": 100}}
    assert all(type(v) is int for v in args["chances"].values())
    desk = FakeDesk(seed=1)
    desk.call("file_outlook", chances={"B01": 12.4})
    assert desk.outlooks == {0: {"B01": 12}}
