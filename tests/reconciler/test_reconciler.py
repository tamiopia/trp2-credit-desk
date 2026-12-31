from credit_desk.reconciler import node
from credit_desk.schemas import Fact


def test_disagreeing_facts_become_one_discrepancy(ctx):
    facts = [Fact(fact_id="1", subject_id="S1", field="status", value="a", record_ids=["r1"]),
             Fact(fact_id="2", subject_id="S1", field="status", value="b", record_ids=["r2"]),
             Fact(fact_id="3", subject_id="S2", field="status", value="a", record_ids=["r3"])]
    out = node({"facts": facts}, ctx)
    assert len(out["discrepancies"]) == 1
    d = out["discrepancies"][0]
    assert d.subject_id == "S1" and d.values == ["a", "b"] and d.record_ids == ["r1", "r2"]
