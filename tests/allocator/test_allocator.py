"""The allocator: limits follow real needs, inside the desk's funds. All figures are made up."""
from conftest import desk, judgment
from credit_desk.allocator import node
from credit_desk.memory.node import remember
from credit_desk.schemas import Group, Signals


def rows(*rs, funds, week=1):
    """(id, limit, drawn, weeks over, suppliers waiting, outlook)"""
    d = desk(*[(r[0], r[1], r[2]) for r in rs], funds=funds)
    d.week = week
    for r in rs:
        d.row(r[0]).weeks_over, d.row(r[0]).waiting = r[3], r[4]
    return d, [judgment(r[0], r[1], outlook=r[5]) for r in rs]


def work(ctx, d, js, paths=None, **kw):
    sigs = [Signals(subject_id=b, need_path=p) for b, p in (paths or {}).items()]
    out = node({"week": d.week, "desk": d, "judgments": js, "signals": sigs, **kw}, ctx)["allocations"]
    return {a.subject_id: a for a in out}


def failing(ctx, b):
    remember(ctx, "signs", b, {"kind": "failing", "why": "a plain sign", "record": "statement:x"})


def statement(pay, weeks):
    """pay(week) gives (way, other party, amount) for each payment."""
    return {"rows": [f"{w}|{way}|{who}|{v}" for w in weeks for way, who, v in pay(w)]}


def in_use(out):
    return sum(max(a.amount, a.drawn) for a in out.values())


def test_limits_stay_when_nothing_is_known_and_money_is_enough(ctx):
    d, js = rows(("B01", 5000, 4500, 0, 0, 5), ("B02", 5000, 3000, 0, 0, 30), funds=10050)
    assert [a.amount for a in work(ctx, d, js).values()] == [5000, 5000]


def test_when_needs_do_not_fit_the_likelier_survivor_gets_more_and_funds_are_never_passed(ctx):
    d, js = rows(("B01", 5000, 4000, 0, 0, 5), ("B02", 5000, 4000, 0, 0, 60), funds=10500)
    out = work(ctx, d, js, {"B01": [6000] * 20, "B02": [6000] * 20})
    assert in_use(out) <= 10500
    assert out["B01"].amount >= 6000 and out["B02"].amount >= out["B02"].drawn


def test_a_failing_borrower_is_held_at_what_it_has_drawn(ctx):
    d, js = rows(("B01", 6000, 5000, 0, 0, 95), ("B02", 6000, 5000, 0, 0, 5), funds=20000)
    failing(ctx, "B01")
    out = work(ctx, d, js, {"B01": [5600] * 20, "B02": [5600] * 20})
    assert out["B01"].amount == 5000 and "no new money" in out["B01"].note and out["B02"].amount >= 5600


def test_nobody_is_raised_while_the_desk_is_over_its_funds(ctx):
    d, js = rows(("B01", 5000, 5600, 2, 600, 30), ("B02", 5000, 5000, 0, 0, 5), funds=10000)
    assert [a.amount for a in work(ctx, d, js).values()] == [5000, 5000]


def test_a_need_is_met_before_it_bites_with_room_others_do_not_use(ctx):
    d, js = rows(("B01", 5000, 4300, 0, 0, 5), ("B02", 5000, 2000, 0, 0, 5), funds=9000)
    out = work(ctx, d, js, {"B01": [4600, 5100, 5300], "B02": [2000] * 3})
    assert out["B01"].amount >= 5300 and "forecast" in out["B01"].note and 2000 <= out["B02"].amount < 5000 and in_use(out) <= 9000


def test_everybodys_next_week_comes_before_anybodys_later_weeks(ctx):
    d, js = rows(("B01", 5000, 5000, 0, 0, 5), ("B02", 2000, 2000, 0, 0, 30), funds=8000)
    out = work(ctx, d, js, {"B01": [5100, 7000, 9000], "B02": [2500, 2500, 2500]})
    assert out["B02"].amount >= 2500 and out["B01"].amount >= 5100 and in_use(out) <= 8000


def test_a_supplier_gets_room_for_what_its_failing_buyer_will_not_pay(ctx):
    weeks = range(-11, 2)
    buyer = statement(lambda w: [("in", "A customer", 300), ("out", "B02 Trading", 500)], weeks)
    d, js = rows(("B01", 4000, 4000, 0, 0, 95), ("B02", 8000, 5000, 0, 0, 5), funds=30000, week=2)
    for b in d.borrowers:
        b.name = f"{b.borrower_id} Trading"
    paths = {"B01": [4300, 4700, 5100, 5500, 5900, 6300, 6700, 7100, 7500, 7900, 8300], "B02": [5000] * 11}
    recs = {"B01": {"statement": buyer}, "B02": {}}
    alone = work(ctx, d, js, paths, records=recs)["B02"].amount
    failing(ctx, "B01")
    d.week = 11
    near_end = work(ctx, d, js, paths, records=recs)
    assert alone == 8000                                            # the room it had is enough while its buyer pays
    assert near_end["B02"].amount > 8000 and "valuation" in near_end["B02"].note


def lot_case(ctx, week=2, price=1.0):
    """Buys a lot of oil every week and sells it two weeks later at a tenth more; the market price has gone up by `price`."""
    ctx.policy["statement"]["weeks_wanted"] = 12
    def pay(w):
        cost = 1000 * (price if w > -6 else 1.0)
        return [("out", "Oil imports", round(cost)), ("in", "Oil buyers", 1100), ("out", "Wages and rent", 50)]
    st = statement(pay, [*range(-55, -25), *range(-11, week)])
    market = {"prices": [{"week": w, "index": 100 * (price if w > -6 else 1.0)} for w in range(-20, week + 3)]}
    d, js = rows(("B01", 6000, 3000, 0, 0, 5), ("B02", 6000, 5000, 0, 0, 5), funds=30000, week=week)
    recs = {"B01": {"statement": st, "file": {"sector": "Oil"}}, "B02": {}}
    return work(ctx, d, js, {"B01": [3000] * 20, "B02": [5000] * 20}, records=recs,
                pages={"handbook": "Oil is bought in whole lots: a lot that doesn't fit is skipped.", "market": market})["B01"].amount


def test_a_lot_that_would_sell_at_a_loss_gets_no_room_and_one_that_pays_does(ctx):
    dear, cheap = lot_case(ctx, price=1.3), lot_case(ctx, price=1.0)
    assert dear < 3000 - 1100 + 1300                                # what it owes, less this week's sale, and not enough for a lot
    assert cheap >= 6000                                            # the room it had, and its lots


def test_near_the_freeze_limits_follow_the_need_up_to_the_valuation(ctx):
    last = int(ctx.policy["quarter"]["weeks"])
    late = [3000] * 8 + [5500] * 6                                  # a season that comes after limits freeze
    for week, enough in ((last - 7, False), (last - 1, True), (last, True)):
        d, js = rows(("B01", 4000, 3000, 0, 0, 5), ("B02", 4000, 2500, 0, 0, 5), funds=11000, week=week)
        out = work(ctx, d, js, {"B01": late, "B02": [2500] * 14})
        assert (out["B01"].amount >= 5500) == enough and in_use(out) <= 11001, week


def test_in_the_last_week_free_money_becomes_room_for_the_carried_only(ctx):
    d, js = rows(("B01", 5000, 4000, 0, 0, 5), ("B02", 5000, 4000, 2, 300, 95), funds=12000, week=int(ctx.policy["quarter"]["weeks"]))
    failing(ctx, "B02")
    out = work(ctx, d, js, {"B01": [4000] * 14, "B02": [4300] * 14})
    assert out["B02"].amount == 4000 and out["B01"].amount == 8000


def test_what_a_group_may_not_have_goes_to_the_others(ctx):
    d, js = rows(("B01", 5000, 5000, 0, 0, 5), ("B02", 4000, 4000, 0, 0, 5), ("B03", 3000, 3000, 0, 0, 5), funds=14000)
    d.borrower_cap = 10000
    paths = {"B01": [8000] * 20, "B02": [4000] * 20, "B03": [4800] * 20}
    out = work(ctx, d, js, paths, groups=[Group(group_id="G", members=["B01", "B02"])])
    assert out["B01"].amount + out["B02"].amount <= 10000 and out["B03"].amount >= 3900


def test_a_lot_that_pays_comes_before_spare_room_for_later_weeks(ctx):
    ctx.policy["statement"]["weeks_wanted"] = 12
    st = statement(lambda w: [("out", "Oil imports", 1000), ("in", "Oil buyers", 1100), ("out", "Wages and rent", 50)], [*range(-55, -25), *range(-11, 2)])
    market = {"prices": [{"week": w, "index": 100} for w in range(-20, 5)]}
    d, js = rows(("B01", 3000, 3000, 0, 0, 5), ("B02", 20000, 10000, 0, 0, 5), funds=22300, week=2)
    out = work(ctx, d, js, {"B01": [3000] * 20, "B02": [10000, 10000, 18000, *[10000] * 17]}, records={"B01": {"statement": st, "file": {"sector": "Oil"}}, "B02": {}},
               pages={"handbook": "Oil is bought in whole lots: a lot that doesn't fit is skipped.", "market": market})
    assert in_use(out) <= 22300 and out["B02"].amount >= 18000
    assert out["B01"].amount >= 3500, out["B01"].amount             # room for a lot, out of what was spare room for the other


def test_lots_already_held_are_not_counted_twice_once_limits_are_about_to_freeze(ctx):
    """Buys a lot for 2000 every week and sells it eight weeks later: what it has drawn holds its eight lots already."""
    week = int(ctx.policy["quarter"]["weeks"]) - 1
    st = statement(lambda w: [("out", "Oil imports", 2000), ("in", "Oil buyers", 2200), ("out", "Wages and rent", 50)], range(-55, week))
    remember(ctx, "lots", "B01", {"buy": "out: Oil imports", "sell": "in: Oil buyers", "gap": 8})       # as found in an earlier week
    d, js = rows(("B01", 18000, 18000, 0, 0, 5), ("B02", 10000, 10000, 0, 0, 5), funds=60000, week=week)
    out = work(ctx, d, js, {"B01": [18000] * 20, "B02": [10000] * 20}, records={"B01": {"statement": st, "file": {"sector": "Oil"}}, "B02": {}},
               pages={"handbook": "Oil is bought in whole lots: a lot that doesn't fit is skipped.",
                      "market": {"prices": [{"week": w, "index": 100} for w in range(-20, week + 3)]}})
    assert 18000 + 2000 <= out["B01"].amount < 18000 + 3 * 2000, out["B01"].amount


def test_the_next_week_of_one_unlikely_to_live_comes_before_the_later_weeks_of_others(ctx):
    d, js = rows(("B01", 5000, 5000, 0, 0, 5), ("B02", 4000, 4000, 0, 300, 90), funds=10000)
    assert js[1].outlook_pct > ctx.policy["allocation"]["support_below_outlook_pct"]
    out = work(ctx, d, js, {"B01": [5000, 9000, 9000], "B02": [4300] * 3})
    assert out["B02"].amount >= 4300 and out["B01"].amount > 5100 and in_use(out) <= 10000
