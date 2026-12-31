from conftest import ev, tick

from credit_desk.escalation import node
from credit_desk.escalation.override_log import all_overrides
from credit_desk.schemas import GuardVerdict

V = [GuardVerdict(subject_id="S1", action="cut", judgment_id="j", allowed=True, needs_human=True),
     GuardVerdict(subject_id="S2", action="keep", judgment_id="k", allowed=True)]


def test_needs_human_becomes_pending_escalation(ctx):
    out = node({"tick": tick("t1"), "verdicts": V}, ctx)
    assert [e.subject_id for e in out["escalations"]] == ["S1"]
    assert "overrides" not in out            # add-on is off


def test_override_log_addon_when_on(ctx):
    ctx.settings["features"]["override_log"] = True
    out = node({"tick": tick("t1"), "verdicts": V, "events": []}, ctx)
    esc_id = out["escalations"][0].escalation_id
    answer = ev("h1", kind="human_decision", escalation_id=esc_id, choice="keep", why="paid in cash")
    out2 = node({"tick": tick("t2"), "verdicts": [], "events": [answer]}, ctx)
    rec = out2["overrides"][0]
    assert (rec.desk_decision, rec.human_choice, rec.why) == ("cut", "keep", "paid in cash")
    assert [o.escalation_id for o in all_overrides(ctx)] == [esc_id]
