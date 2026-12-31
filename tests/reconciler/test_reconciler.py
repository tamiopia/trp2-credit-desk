from credit_desk.reconciler import node
from credit_desk.schemas import Fact


def test_file_and_desk_disagree_desk_wins_with_a_reason(ctx):
    facts = [Fact(fact_id="1", subject_id="B01", field="drawn", value=5200, record_ids=["desk:w3"], source="desk"),
             Fact(fact_id="2", subject_id="B01", field="drawn", value=4100, record_ids=["file:B01"], source="file"),
             Fact(fact_id="3", subject_id="B02", field="drawn", value=1000, record_ids=["desk:w3"], source="desk"),
             Fact(fact_id="4", subject_id="B02", field="drawn", value=1010, record_ids=["statement:B02:w3"], source="statement")]
    out = node({"week": 3, "facts": facts}, ctx)["discrepancies"]
    assert len(out) == 1                               # B02 is within tolerance
    d = out[0]
    assert d.settled_value == 5200 and d.trusted_record == "desk:w3" and "file" in d.reason and d.status == "resolved"
