from credit_desk.guard import node
from credit_desk.schemas import Allocation


def test_one_verdict_per_allocation(ctx):
    out = node({"allocations": [Allocation(subject_id="S1", action="x", judgment_id="j")]}, ctx)["verdicts"]
    assert len(out) == 1 and out[0].subject_id == "S1"
