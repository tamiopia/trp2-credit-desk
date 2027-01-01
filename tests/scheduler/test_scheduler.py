from conftest import desk, judgment, tick
from credit_desk.scheduler import node
from credit_desk.schemas import Escalation, GuardVerdict
from credit_desk.tools import FakeDesk


def setup(week=2):
    d = desk(("B01", 6000, 5000), ("B02", 6000, 5000), ("B03", 6000, 5000), week=week)
    vs = [GuardVerdict(subject_id=b, action="set_limit", judgment_id=f"j{b}", allowed=True, amount=a)
          for b, a in (("B01", 6500), ("B02", 5500), ("B03", 7000))]
    js = [judgment("B01", 6500, outlook=50, visit_value=0.9, ask_security=True), judgment("B02", 5500, visit_value=0.5),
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
            "judgments": [judgment(b, 6000, outlook=o, ask_security=True) for b, o in outlooks.items()]}


def test_security_stays_inside_the_harsh_steps_of_four_weeks_most_at_risk_first(ctx):
    ctx.tools = FakeDesk(seed=1, n=5)
    asked = lambda week, **o: [a.subject_id for a in node(asking(week, o), ctx)["scheduled"] if a.action == "ask_security"]  # noqa: E731
    assert asked(2, B01=42, B02=60, B03=45, B04=30) == ["B02", "B03"]      # two, and never B04, which isn't weak
    assert asked(5, B01=42) == []                                         # weeks 2 to 5 are one window
    assert asked(6, B01=42) == ["B01"]


def test_security_already_on_the_desk_page_is_not_asked_again(ctx):
    ctx.tools = FakeDesk(seed=1, n=2)
    sent = node(asking(3, {"B01": 50, "B02": 50}, B01="registered", B02="none"), ctx)["scheduled"]
    assert [a.subject_id for a in sent if a.action == "ask_security"] == ["B02"]
