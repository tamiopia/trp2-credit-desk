from conftest import desk, judgment, tick
from credit_desk.scheduler import node
from credit_desk.schemas import Escalation, GuardVerdict
from credit_desk.tools import FakeDesk


def setup(week=2):
    d = desk(("B01", 6000, 5000), ("B02", 6000, 5000), ("B03", 6000, 5000), week=week)
    vs = [GuardVerdict(subject_id=b, action="set_limit", judgment_id=f"j{b}", allowed=True, amount=a)
          for b, a in (("B01", 6500), ("B02", 5500), ("B03", 7000))]
    js = [judgment("B01", 6500, visit_value=0.9, ask_security=True), judgment("B02", 5500, visit_value=0.5),
          judgment("B03", 7000, visit_value=0.1)]
    esc = [Escalation(escalation_id="e", subject_id="B03", action="set_limit", judgment_id="jB03", reason="big raise")]
    return {"tick": tick("t", week), "week": week, "desk": d, "verdicts": vs, "judgments": js, "escalations": esc}


def test_moves_are_sent_once_cuts_first_held_at_old(ctx):
    fd = FakeDesk(seed=1, n=3)
    ctx.tools = fd
    sent = node(setup(), ctx)["scheduled"]
    limits = [(a.subject_id, a.amount) for a in sent if a.action == "set_limit"]
    assert limits[0] == ("B02", 5500)                            # the cut goes first
    assert ("B03", 6000) in limits                               # escalated: held at the current limit
    kinds = [a.action for a in sent]
    assert kinds.count("send_officer") == 2 and "file_outlook" in kinds and "ask_security" in kinds
    n = len(fd.calls)
    again = node(setup(), ctx)["scheduled"]                      # same week again: nothing new goes out
    assert len(fd.calls) == n and all(a.result == "already sent" for a in again)


def test_no_outlook_outside_the_filing_weeks(ctx):
    ctx.tools = FakeDesk(seed=1, n=3)
    sent = node(setup(week=3), ctx)["scheduled"]
    assert "file_outlook" not in [a.action for a in sent]
