from conftest import desk, judgment
from credit_desk.allocator import node as allocate
from credit_desk.memory.node import remember
from credit_desk.risk import closed, left, standing, squeezed
from credit_desk.schemas import Signals
from credit_desk.zombie import node as zombies


def cut(ctx, standing="healthy", week=3, before=5000.0):
    remember(ctx, "cuts", "B01", {"week": week, "from": before, "standing": standing})
    ctx.extras["week"] = 5
    d = desk(("B01", 3000, 3000), ("B02", 5000, 4100), funds=9000)
    d.row("B01").waiting = 400
    return d


def test_pressure_from_our_own_cut_is_not_distress_and_the_room_goes_back(ctx):
    d = cut(ctx)
    row = d.row("B01")
    assert squeezed(row, ctx) == 5000 and standing(row, 10, ctx) == "healthy"
    assert zombies({"desk": d, "signals": [Signals(subject_id="B01", use_pct=100)]}, ctx)["zombies"] == []
    out = {a.subject_id: a.amount for a in allocate({"week": 5, "desk": d, "judgments": [judgment("B01", 3000), judgment("B02", 5800)]}, ctx)["allocations"]}
    assert out["B01"] >= 3400 and out["B02"] <= 5600             # what it owes and its suppliers wait for, before the other's spare room


def test_a_weak_borrower_an_old_cut_or_a_bigger_need_is_not_our_squeeze(ctx):
    assert squeezed(cut(ctx, standing="weak").row("B01"), ctx) is None
    assert squeezed(cut(ctx, week=-6).row("B01"), ctx) is None
    assert squeezed(cut(ctx, before=3200.0).row("B01"), ctx) is None


def test_left_and_stopped_are_both_closed_but_not_the_same(ctx):
    d = desk(("B01", 0, 0), ("B02", 1, 1))
    d.row("B01").status, d.row("B02").status = "left the bank", "stopped trading"
    assert left(d.row("B01")) and not left(d.row("B02")) and closed(d.row("B01")) and closed(d.row("B02"))
