from credit_desk.lots import advanced, size


def season(**sales):
    return {"costs": {w: 2000 for w in range(-50, -44)}, "sales": {w + 7: 2400 for w in range(-50, -44)} | {int(k[1:]): v for k, v in sales.items()}, "gap": 7}


def test_money_from_the_buyer_with_no_lot_behind_it_is_an_advance():
    assert advanced(season(w0=950), 1) and advanced(season(w0=950), 6)
    assert not advanced(season(), 3)                                # nothing paid this season
    weekly = {"costs": {w: 1000 for w in range(-20, 3)}, "sales": {w + 4: 900 for w in range(-20, 3)}, "gap": 4}
    assert not advanced(weekly, 3)                                  # paid for the lots it sold


def test_a_lot_costs_what_the_last_ones_did_even_after_a_pause():
    lot = {"costs": {**{w: 1000 for w in range(-55, -25)}, **{w: 1600 for w in range(-11, 1)}}, "sales": {}, "gap": 4}
    assert size(lot, 2) == size(lot, 10) == 1600
    assert size(season(), 2) == 2000                                # none bought for a year: those of last season
