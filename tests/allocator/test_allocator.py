from conftest import desk, judgment
from credit_desk.allocator import node


def test_raises_are_cut_back_to_fit_funds_least_valuable_first(ctx):
    d = desk(("B01", 5000, 4000), ("B02", 5000, 4000), funds=11000)
    js = [judgment("B01", 6000, outlook=5), judgment("B02", 6000, outlook=60)]
    out = {a.subject_id: a for a in node({"week": 1, "desk": d, "judgments": js}, ctx)["allocations"]}
    total = sum(max(a.amount, a.drawn) for a in out.values())
    assert total <= 11000 * 0.98 + 1
    assert out["B01"].amount > out["B02"].amount          # the likelier survivor keeps more
    assert out["B02"].amount >= out["B02"].drawn          # never below drawn here
