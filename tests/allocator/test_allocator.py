from credit_desk.allocator import node
from credit_desk.schemas import Judgment


def test_one_allocation_per_judgment_by_confidence(ctx):
    js = [Judgment(judgment_id="a", subject_id="S1", decision="x", confidence=0.2),
          Judgment(judgment_id="b", subject_id="S2", decision="y", confidence=0.9)]
    out = node({"judgments": js}, ctx)["allocations"]
    assert [(a.subject_id, a.priority) for a in out] == [("S2", 0), ("S1", 1)]
