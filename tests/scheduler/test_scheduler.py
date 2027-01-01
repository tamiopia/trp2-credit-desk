import sys

import pytest

from conftest import desk, judgment, tick
from credit_desk.memory.node import recall
from credit_desk.risk import closed
from credit_desk.scheduler import node
from credit_desk.schemas import Escalation, GuardVerdict
from credit_desk.security import secured
from credit_desk.tools import FakeDesk


@pytest.fixture(autouse=True)
def lost_loans(monkeypatch):
    """Here only the answer matters: 'no' means every condition in security.py holds (its own tests are in test_security.py)."""
    def against(bid, state, ctx):
        row, j = state["desk"].row(bid), next(j for j in state["judgments"] if j.subject_id == bid)
        return [] if j.can_repay == "no" and not closed(row) and not secured(row) and not recall(ctx, "security", bid) else ["no reason"]
    monkeypatch.setattr(sys.modules[node.__module__], "reasons_against", against)


def setup(week=2):
    d = desk(("B01", 6000, 5000), ("B02", 6000, 5000), ("B03", 6000, 5000), week=week)
    vs = [GuardVerdict(subject_id=b, action="set_limit", judgment_id=f"j{b}", allowed=True, amount=a)
          for b, a in (("B01", 6500), ("B02", 5500), ("B03", 7000))]
    js = [judgment("B01", 6500, outlook=50, visit_value=0.9, can_repay="no"), judgment("B02", 5500, visit_value=0.5),
          judgment("B03", 7000, visit_value=0.1)]
    esc = [Escalation(escalation_id="e", subject_id="B03", action="set_limit", judgment_id="jB03", reason="big raise")]
    return {"tick": tick("t", week), "week": week, "desk": d, "verdicts": vs, "judgments": js, "escalations": esc}


def test_moves_are_sent_once_cuts_first_held_at_old(ctx):
    fd = FakeDesk(seed=1, n=3)
    ctx.tools = fd
    sent = node(setup(), ctx)["scheduled"]
    limits = [(a.subject_id, a.amount) for a in sent if a.action == "set_limit"]
    assert limits[0] == ("B02", 5500)                            # the cut goes first
    assert "B03" not in dict(limits)                             # escalated: held at the current limit, so nothing to send
    kinds = [a.action for a in sent]
    assert kinds.count("send_officer") == 2 and "file_outlook" in kinds and "ask_security" in kinds
    n = len(fd.calls)
    again = node(setup(), ctx)["scheduled"]                      # same week again: nothing new goes out
    assert len(fd.calls) == n and all(a.result == "already sent" for a in again)


def test_no_outlook_outside_the_filing_weeks(ctx):
    ctx.tools = FakeDesk(seed=1, n=3)
    sent = node(setup(week=3), ctx)["scheduled"]
    assert "file_outlook" not in [a.action for a in sent]


def test_nothing_is_sent_to_a_borrower_that_stopped_or_for_a_limit_that_stays(ctx):
    ctx.tools = FakeDesk(seed=1, n=3)
    st = setup(week=3)
    st["desk"].row("B01").status = "stopped trading"
    st["verdicts"][1].amount = 6000                              # B02 keeps its limit
    sent = node(st, ctx)["scheduled"]
    assert [(a.action, a.subject_id) for a in sent] == [("send_officer", "B02"), ("send_officer", "B03")]


def asking(week, outlooks, **rows):
    d = desk(*[(b, 6000, 5000) for b in outlooks], week=week)
    for b, v in rows.items():
        d.row(b).security = v
    return {"tick": tick("t", week), "week": week, "desk": d, "verdicts": [],
            "judgments": [judgment(b, 6000, outlook=o, can_repay="no") for b, o in outlooks.items()]}


def test_security_stays_inside_the_harsh_steps_of_four_weeks_most_at_risk_first(ctx):
    ctx.tools = FakeDesk(seed=1, n=5)
    asked = lambda week, **o: [a.subject_id for a in node(asking(week, o), ctx)["scheduled"] if a.action == "ask_security"]  # noqa: E731
    assert asked(2, B01=42, B02=60, B03=45, B04=30) == ["B02", "B03"]      # two, where most could be lost
    assert asked(5, B01=42) == []                                         # weeks 2 to 5 are one window
    assert asked(6, B01=42) == ["B01"]


def test_security_already_on_the_desk_page_is_not_asked_again(ctx):
    ctx.tools = FakeDesk(seed=1, n=2)
    sent = node(asking(3, {"B01": 50, "B02": 50}, B01="registered", B02="none"), ctx)["scheduled"]
    assert [a.subject_id for a in sent if a.action == "ask_security"] == ["B02"]


def test_the_reason_sent_fits_the_move_that_is_sent(ctx):
    from credit_desk.schemas import Allocation

    ctx.tools = FakeDesk(seed=1, n=3)
    st = setup(week=3)
    st["judgments"][1] = judgment("B02", 6400, decision="raise", rationale="raise, sales are up")          # sent: a cut to 5,500
    st["judgments"][0].rationale = "raise, steady"                                                        # sent: the raise it meant
    st["allocations"] = [Allocation(subject_id="B02", action="set_limit", judgment_id="j", note="unused room freed")]
    why = {a.subject_id: a.reason for a in node(st, ctx)["scheduled"] if a.action == "set_limit"}
    assert why["B02"] == "Limit cut from 6000 to 5500: unused room freed"
    assert why["B01"] == "Limit raised from 6000 to 6500: raise, steady"


def test_visits_go_to_the_unvisited_before_a_repeat_of_the_same_report(ctx):
    ctx.tools = FakeDesk(seed=1, n=5)
    ctx.tools._t_send_officer = lambda **_: {"seen": "the same as ever"}
    seen = []
    for week in range(1, 7):
        st = asking(week, {f"B0{i}": 50 for i in range(1, 6)})
        for j in st["judgments"]:
            j.visit_value = 0.5 if j.subject_id in ("B01", "B02") else 0.3
        seen.append({a.subject_id for a in node(st, ctx)["scheduled"] if a.action == "send_officer"})
    assert seen[0] == {"B01", "B02"} and seen[0] | seen[1] | seen[2] == {"B01", "B02", "B03", "B04", "B05"}
