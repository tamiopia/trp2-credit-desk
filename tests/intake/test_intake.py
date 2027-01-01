import time
from pathlib import Path

from credit_desk.intake.frontdoor import FrontDoor, find_url_token, tick_from
from credit_desk.runner import DeskRunner
from credit_desk.schemas import TickInput
from credit_desk.tools import FakeDesk
from credit_desk.tools.node import WRITES


def test_tick_and_session_fields_are_found_not_assumed():
    t = tick_from({"event_id": "e1", "kind": "week.opened", "payload": {"week": 3}, "virtual_now": "x"})
    assert (t.tick_id, t.week, t.final) == ("e1", 3, False)
    assert tick_from({"event_id": "e2", "kind": "book.valued"}).final
    url, tok = find_url_token({"run_id": "r", "world": {"mcp_url": "https://x/mcp", "operator_token": "s3cret"}})
    assert (url, tok) == ("https://x/mcp", "s3cret")


def test_a_tick_arriving_twice_is_worked_once_also_after_a_restart(tmp_path: Path):
    desk = FakeDesk(seed=4)
    desk.advance()
    kw = dict(llm=None, data_dir=tmp_path / "data", runs_dir=tmp_path / "runs")
    r1 = DeskRunner("run-x", desk, **kw)
    r1.open()
    r1.work(TickInput(tick_id="w1", week=1))
    n = len([c for c in desk.calls if c[0] in WRITES])
    assert n >= 2                                                # the two visits at least
    r1.work(TickInput(tick_id="w1", week=1))                     # the same tick again
    r2 = DeskRunner("run-x", desk, **kw)                         # a restart: new process, same data folder
    out = r2.work(TickInput(tick_id="w1-resent", week=1))        # the same week under a new id
    assert len([c for c in desk.calls if c[0] in WRITES]) == n
    assert out["summary"].startswith("repeat tick")
    assert len([c for c in desk.calls if c[0] == "open_desk"]) == 1


def test_frontdoor_answers_a_repeat_deliver_with_its_first_answer(tmp_path: Path):
    desk = FakeDesk(seed=5)
    desk.advance()
    fd = FrontDoor(tmp_path, desk_factory=lambda rid, url, tok: DeskRunner(rid, desk, llm=None, data_dir=tmp_path / "d",
                                                                             runs_dir=tmp_path / "r"))
    assert fd.call("describe", {})["contract"] == "operator"
    assert fd.call("start_session", {"run_id": "r1", "world": {"mcp_url": "https://x", "operator_token": "t"}})["accepted"]
    time.sleep(0.2)
    a1 = fd.call("deliver", {"event_id": "e1", "kind": "week.opened", "payload": {"week": 1}})
    a2 = fd.call("deliver", {"event_id": "e1", "kind": "week.opened", "payload": {"week": 1}})
    assert a1 == a2 and a1["status"] == "handled"
    assert len([c for c in desk.calls if c[0] == "send_officer"]) == 2
    assert fd.call("status", {})["state"] in ("idle", "working")
    assert fd.call("stop", {"stop_id": "s"})["stopped"]


def _floats(obj):
    if isinstance(obj, float):
        return [obj]
    if isinstance(obj, dict):
        return [f for v in obj.values() for f in _floats(v)]
    if isinstance(obj, list):
        return [f for v in obj for f in _floats(v)]
    return []


def test_contract_answers_carry_no_decimal_numbers_and_valid_statuses(tmp_path: Path):
    """Week 3 lesson (staff, Dec 26): a decimal number in a deliver reply saved it as empty and every case
    scored wrong_outcome. status must be handled, accepted, deferred or ignored, with the event_id sent."""
    desk = FakeDesk(seed=8)
    desk.advance()
    fd = FrontDoor(tmp_path, desk_factory=lambda rid, url, tok: DeskRunner(rid, desk, llm=None, data_dir=tmp_path / "d",
                                                                             runs_dir=tmp_path / "r"))
    answers = [fd.call("describe", {}), fd.call("start_session", {"run_id": "r2", "world": {"mcp_url": "https://x", "operator_token": "t"}})]
    time.sleep(0.2)
    d = fd.call("deliver", {"event_id": "e9", "kind": "week.opened", "payload": {"week": 1}})
    answers += [d, fd.call("status", {}), fd.call("stop", {"stop_id": "s9"})]
    assert d["event_id"] == "e9" and d["status"] in ("handled", "accepted", "deferred", "ignored")
    assert all(_floats(a) == [] for a in answers)
