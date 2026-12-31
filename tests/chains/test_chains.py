from conftest import desk
from credit_desk.chains import node
from credit_desk.schemas import BorrowerRow


def test_shared_owner_is_a_group_and_a_named_customer_is_a_trade_link(ctx):
    d = desk(("B01", 1, 1), ("B02", 1, 1), ("B03", 1, 1))
    d.borrowers = [BorrowerRow(borrower_id=b.borrower_id, name=n, limit=1, drawn=1)
                   for b, n in zip(d.borrowers, ["Alpha Steel", "Beta Build", "Gamma Shop"])]
    records = {"B01": {"file": {"owners": ["Owner X"], "main_customers": ["Beta Build"]}},
               "B02": {"file": {"owners": ["Owner Y"], "main_customers": ["City Office"]}},
               "B03": {"file": {"owners": ["owner x"], "main_customers": ["City Office"]}}}
    out = node({"desk": d, "records": records}, ctx)
    assert [g.members for g in out["groups"]] == [["B01", "B03"]]
    kinds = {(l.subject_id, l.other, l.kind) for l in out["links"]}
    assert ("B01", "B02", "trade") in kinds
    assert ("B02", "city office", "payer") in kinds and ("B03", "city office", "payer") in kinds
