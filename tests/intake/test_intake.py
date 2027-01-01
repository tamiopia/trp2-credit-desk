import time
from pathlib import Path

from credit_desk.intake.frontdoor import FrontDoor, find_url_token, tick_from
from credit_desk.intake.relay import deadline_ms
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


class SlowDesk:
    """Each week takes `took` seconds."""
    def __init__(self, took):
        self.took, self.worked = took, []

    def open(self):
        pass

    def work(self, tick):
        time.sleep(self.took)
        self.worked.append(tick.week)
        return {"summary": f"week {tick.week}"}


def _door(tmp_path, desk):
    fd = FrontDoor(tmp_path, desk_factory=lambda rid, url, tok: desk)
    fd.call("start_session", {"run_id": "r", "world": {"mcp_url": "https://x", "operator_token": "t"}})
    return fd


def test_deliver_waits_until_shortly_before_the_deadline(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("CREDIT_DESK_DELIVER_WAIT_S", "0.1")      # without a deadline it would give up at once
    fd = _door(tmp_path, SlowDesk(0.6))
    due = (time.time() + 15 + 5) * 1000                          # 15 s is kept for the reply
    a = fd.call("deliver", {"event_id": "e1", "payload": {"week": 1}, "_deadline_wall_ms": due})
    assert a["status"] == "handled"
    due = (time.time() + 15 + 0.1) * 1000
    t0 = time.time()
    fd.runner.took = 5                                           # longer than any delay of a busy computer
    b = fd.call("deliver", {"event_id": "e2", "payload": {"week": 2}, "_deadline_wall_ms": due})
    assert b["status"] == "deferred" and time.time() - t0 < 4


def test_a_week_still_waiting_when_a_newer_one_arrives_is_dropped(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("CREDIT_DESK_DELIVER_WAIT_S", "0.05")
    desk = SlowDesk(0.6)
    fd = _door(tmp_path, desk)
    for w in (1, 2, 3):
        fd.call("deliver", {"event_id": f"e{w}", "payload": {"week": w}})
    t0 = time.time()
    while len(desk.worked) < 2 and time.time() - t0 < 5:
        time.sleep(0.05)
    assert desk.worked == [1, 3]


def test_the_relays_deadline_is_read_as_it_is_sent():
    assert deadline_ms({"deadline": "2027-01-01T07:36:18.061000+00:00"}) == 1798788978061.0
    assert deadline_ms({"deadline": "2027-01-01T07:36:18Z"}) == 1798788978000.0
    assert deadline_ms({"deadline_wall_ms": 1798788978061}) == 1798788978061
    assert deadline_ms({"deadline": 1798788978}) == 1798788978000.0
    assert deadline_ms({}) is None and deadline_ms({"deadline": "soon"}) is None


def test_the_end_of_the_quarter_is_known_by_its_id_too():
    assert tick_from({"event_id": "CD-END", "kind": "tick"}).final                 # the first practice run's last message
    assert not tick_from({"event_id": "CD-W13", "kind": "tick", "payload": {"week": 13}}).final
    assert not tick_from({"event_id": "weekend-3", "kind": "tick"}).final


def test_the_end_message_records_the_valuation_and_moves_nothing(tmp_path: Path):
    import json

    desk = FakeDesk(seed=5)
    fd = FrontDoor(tmp_path, desk_factory=lambda rid, url, tok: DeskRunner(rid, desk, llm=None, data_dir=tmp_path / "d",
                                                                             runs_dir=tmp_path / "r"))
    fd.call("start_session", {"run_id": "r1", "world": {"mcp_url": "https://x", "operator_token": "t"}})
    a = fd.call("deliver", {"event_id": "CD-END", "kind": "tick"})
    assert a["status"] == "handled" and a["summary"] == "valuation recorded"
    assert len(json.loads((tmp_path / "r" / "r1" / "valuation.json").read_text(encoding="utf-8"))["borrowers"]) == 10
    assert {c[0] for c in desk.calls} == {"open_desk", "read_desk"}


def test_a_new_run_with_the_same_week_ids_is_worked_not_answered_from_the_run_before(tmp_path: Path):
    """Practice run 01a2d1c7: every run sends the same ids, so the whole quarter got the last run's answers."""
    desks = {"r1": SlowDesk(0), "r2": SlowDesk(0)}
    for restart in (False, True):                                # the same process, and a desk started again
        fd = FrontDoor(tmp_path / str(restart), desk_factory=lambda rid, url, tok: desks[rid])
        for rid in desks:
            desks[rid].worked.clear()
            if restart:
                fd = FrontDoor(tmp_path / str(restart), desk_factory=lambda rid, url, tok: desks[rid])
            fd.call("start_session", {"run_id": rid, "world": {"mcp_url": "https://x", "operator_token": "t"}})
            for _ in range(2):                                   # a repeat within the run is still answered once
                assert fd.call("deliver", {"event_id": "W01", "payload": {"week": 1}})["status"] == "handled"
        assert desks["r1"].worked == desks["r2"].worked == [1]


def test_a_stop_is_kept_per_run_and_a_stored_answer_is_logged(tmp_path: Path, capsys):
    fd = FrontDoor(tmp_path, desk_factory=lambda rid, url, tok: SlowDesk(0))
    for rid in ("r1", "r2"):
        fd.call("start_session", {"run_id": rid, "world": {"mcp_url": "https://x", "operator_token": "t"}})
        assert not fd.killed
        fd.call("deliver", {"event_id": "W01", "payload": {"week": 1}})
        assert "answered from store" not in capsys.readouterr().out
        fd.call("deliver", {"event_id": "W01", "payload": {"week": 1}})
        assert "deliver W01: answered from store (handled)" in capsys.readouterr().out
        fd.call("stop", {"stop_id": "s1"})
        assert fd.killed                                         # the second run's stop really stops it


def test_a_week_queued_by_the_run_before_is_not_worked_in_the_new_run(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("CREDIT_DESK_DELIVER_WAIT_S", "0")
    desks = {"r1": SlowDesk(0.5), "r2": SlowDesk(0)}
    fd = FrontDoor(tmp_path, desk_factory=lambda rid, url, tok: desks[rid])
    session = lambda rid: fd.call("start_session", {"run_id": rid, "world": {"mcp_url": "https://x", "operator_token": "t"}})  # noqa: E731
    session("r1")
    fd.call("deliver", {"event_id": "W01", "payload": {"week": 1}})
    time.sleep(0.1)                                              # r1 is working week 1
    fd.call("deliver", {"event_id": "W02", "payload": {"week": 2}})
    session("r2")
    time.sleep(1)
    assert desks["r1"].worked == [1] and desks["r2"].worked == []


def test_a_week_that_arrives_while_the_session_is_being_made_is_worked(tmp_path: Path):
    """Practice run 01a2d239: week 1 came 0.27 s after start_session and was answered "handled, no session"."""
    import threading

    desks = []

    def slow(rid, url, tok):
        time.sleep(0.4)
        desks.append(SlowDesk(0))
        return desks[-1]
    fd = FrontDoor(tmp_path, desk_factory=slow)
    session = {"run_id": "r", "world": {"mcp_url": "https://x", "operator_token": "t"}}
    t = threading.Timer(0.2, fd.call, ("start_session", session))       # the week even arrives first
    t.start()
    a = fd.call("deliver", {"event_id": "W01", "payload": {"week": 1}, "_deadline_wall_ms": (time.time() + 60) * 1000})
    t.join()
    assert a["status"] == "handled" and desks[0].worked == [1]


def test_a_week_nobody_worked_is_not_handled_and_a_repeat_works_it(tmp_path: Path, monkeypatch):
    desk = SlowDesk(0)
    fd = _door(tmp_path, desk)
    monkeypatch.setattr(desk, "work", lambda tick: 1 / 0)
    msg = {"event_id": "W01", "payload": {"week": 1}}
    a = fd.call("deliver", msg)
    assert a["status"] == "deferred" and a["summary"].startswith("error")
    monkeypatch.undo()
    assert fd.call("deliver", msg)["status"] == "handled" and desk.worked == [1]
