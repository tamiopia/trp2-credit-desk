from conftest import tick

from credit_desk.scheduler import node
from credit_desk.schemas import Escalation, GuardVerdict


def test_schedules_allowed_skips_escalated_and_never_twice(ctx):
    vs = [GuardVerdict(subject_id="S1", action="a", judgment_id="j1", allowed=True),
          GuardVerdict(subject_id="S2", action="b", judgment_id="j2", allowed=False),
          GuardVerdict(subject_id="S3", action="c", judgment_id="j3", allowed=True, needs_human=True)]
    esc = [Escalation(escalation_id="e", subject_id="S3", action="c", judgment_id="j3")]
    state = {"tick": tick("t1"), "verdicts": vs, "escalations": esc}
    first = node(state, ctx)["scheduled"]
    assert [a.subject_id for a in first] == ["S1"]
    assert node(state, ctx)["scheduled"] == []     # same key already in memory
