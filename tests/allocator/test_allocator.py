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


def rows(*rs, funds):
    """(id, limit, drawn, weeks over, suppliers waiting, outlook)"""
    d = desk(*[(r[0], r[1], r[2]) for r in rs], funds=funds)
    for r in rs:
        d.row(r[0]).weeks_over, d.row(r[0]).waiting = r[3], r[4]
    return d, [judgment(r[0], r[1], outlook=r[5]) for r in rs]


def work(ctx, d, js, **kw):
    return {a.subject_id: a for a in node({"week": 1, "desk": d, "judgments": js, **kw}, ctx)["allocations"]}


def test_when_money_is_short_the_riskiest_give_way_before_the_healthy(ctx):
    d, js = rows(("B01", 6000, 2000, 0, 0, 5), ("B02", 6000, 4000, 0, 300, 20), ("B03", 6000, 4000, 0, 0, 60), funds=17000)
    out = work(ctx, d, js)
    assert out["B01"].amount == 6000                             # the most unused room, and healthy: untouched
    assert out["B02"].amount == 5000 and out["B03"].amount == 6000     # suppliers waiting comes before a high outlook


def test_a_healthy_borrower_keeps_its_recent_peak_and_a_buffer_even_over_funds(ctx):
    from credit_desk.schemas import Signals

    d, js = rows(("B01", 6000, 2000, 0, 0, 5), ("B02", 9000, 9000, 0, 0, 80), funds=11000)
    out = work(ctx, d, js, signals=[Signals(subject_id="B01", peak_drawn=3600)])
    assert out["B01"].amount == 4500 and out["B02"].amount == 9000     # 3,600 and a quarter; the desk stays over


def test_the_reserve_holds_back_raises_but_cuts_nobody(ctx):
    d, js = rows(("B01", 5000, 3000, 0, 0, 5), ("B02", 5000, 3000, 0, 0, 30), funds=10050)
    assert [a.amount for a in work(ctx, d, js).values()] == [5000, 5000]
    js[0].proposed_limit = 5500
    assert [a.amount for a in work(ctx, d, js).values()] == [5000, 5000]


def test_a_borrower_over_its_limit_is_carried_early_or_let_go(ctx):
    d, js = rows(("B01", 5000, 5300, 1, 600, 45), ("B02", 5000, 5300, 1, 600, 92), ("B03", 6000, 2000, 0, 0, 5), funds=20000)
    out = work(ctx, d, js)
    assert out["B01"].amount == 6000 and "carried" in out["B01"].note      # a fifth in one week, no more
    assert out["B02"].amount == 5000                                       # too likely to stop: not fed
    d.row("B01").limit = js[0].proposed_limit = 6000.0
    d.row("B01").drawn, d.row("B01").waiting = 6400.0, 600.0
    assert work(ctx, d, js)["B01"].amount == 6250                          # a quarter over its first limit in all


def test_help_for_a_weak_one_never_comes_out_of_a_healthy_ones_room(ctx):
    d, js = rows(("B01", 5000, 5000, 0, 500, 30), ("B02", 6000, 2000, 0, 0, 5), funds=11000)
    out = work(ctx, d, js)
    assert out["B01"].amount == 5000 and out["B02"].amount == 6000
    d.funds = 11500                                                       # idle money is used
    assert work(ctx, d, js)["B01"].amount == 5500


def test_nobody_is_raised_while_the_desk_is_over_its_funds(ctx):
    d, js = rows(("B01", 5000, 5600, 2, 600, 30), ("B02", 5000, 5000, 0, 0, 5), funds=10000)
    assert [a.amount for a in work(ctx, d, js).values()] == [5000, 5000]


def test_a_borrower_with_plenty_of_unused_room_gets_no_raise(ctx):
    d = desk(("B01", 5000, 1200), ("B02", 5000, 4200), funds=20000)
    out = work(ctx, d, [judgment("B01", 6000, outlook=5), judgment("B02", 5600, outlook=5)])
    assert out["B01"].amount == 5000 and out["B02"].amount == 5600


def forecast(ctx, d, js, paths):
    from credit_desk.schemas import Signals
    out = node({"desk": d, "week": d.week, "judgments": js, "signals": [Signals(subject_id=b, need_path=p) for b, p in paths.items()]}, ctx)
    return {a.subject_id: a for a in out["allocations"]}


def test_a_healthy_borrower_is_raised_before_its_forecast_need_bites(ctx):
    d = desk(("B01", 5000, 4300), ("B02", 5000, 2000), funds=12000)
    out = forecast(ctx, d, [judgment("B01", 5000, 5), judgment("B02", 5000, 5)], {"B01": [4600, 5100, 5300], "B02": [2000] * 3})
    assert out["B01"].amount == 5830 and "forecast" in out["B01"].note and out["B02"].amount == 5000


def test_room_is_freed_before_the_desk_goes_over_its_funds(ctx):
    d, js = rows(("B01", 5000, 5600, 1, 500, 90), ("B02", 6000, 2000, 0, 0, 5), funds=11700)
    out = forecast(ctx, d, js, {"B01": [6900, 7600, 8200], "B02": [2000] * 3})
    assert out["B02"].amount == 5300                # B01 will have drawn 6400 next week, 500 of it left waiting


def test_an_urgent_need_takes_other_healthy_ones_spare_buffer_and_a_later_one_doesnt(ctx):
    for path, b02 in (([5200, 5400, 5500], 3300), ([4900, 4950, 5600], 3750)):
        d = desk(("B01", 5000, 4900), ("B02", 3750, 3000), funds=8750)
        out = forecast(ctx, d, [judgment("B01", 5000, 5), judgment("B02", 3750, 5)], {"B01": path, "B02": [3000] * 3})
        assert out["B02"].amount == b02 and out["B01"].amount == 8750 - b02


def test_a_desk_over_its_funds_takes_back_spare_buffer_but_never_forecast_need(ctx):
    from credit_desk.schemas import Signals

    d, js = rows(("B01", 7000, 5200, 0, 0, 5), ("B02", 6700, 7400, 5, 0, 95), funds=14000)
    sig = [Signals(subject_id="B01", peak_drawn=6500, need_path=[5200] * 3), Signals(subject_id="B02", need_path=[7400] * 3)]
    assert work(ctx, d, js, signals=sig)["B01"].amount == 6600             # only what is over: 400
    d.funds = 12000
    assert work(ctx, d, js, signals=sig)["B01"].amount == 5720             # never under its forecast need and a tenth


def test_before_the_freeze_limits_follow_the_need_up_to_the_valuation(ctx):
    last = int(ctx.policy["quarter"]["weeks"])
    late = [3000] * 8 + [5500] * 6                          # a season that comes after limits freeze
    for week, want in ((last - 6, 5000), (last - 3, 5000), (last - 1, 6000), (last, 6000)):     # early enough to get there in steps of a fifth
        d = desk(("B01", 5000, 3000), ("B02", 6000, 2500), funds=11000)
        d.week = week
        out = forecast(ctx, d, [judgment("B01", 5000, 5), judgment("B02", 6000, 5)], {"B01": late, "B02": [2500] * 14})
        assert out["B01"].amount == want, week
        assert out["B02"].amount >= 2750 and out["B01"].amount + out["B02"].amount <= 11000


def test_in_the_last_week_free_money_becomes_room_for_sound_borrowers_only(ctx):
    d, js = rows(("B01", 5000, 4000, 0, 0, 5), ("B02", 5000, 4000, 2, 300, 90), funds=12000)
    last = int(ctx.policy["quarter"]["weeks"])
    for week, want in ((last - 1, 5000), (last, 6000)):
        d.week = week
        out = forecast(ctx, d, js, {"B01": [4000] * 14, "B02": [4300] * 14})
        assert out["B01"].amount == want and out["B02"].amount <= 5000
