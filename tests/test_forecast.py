from credit_desk.forecast import need_path, pace, weeks_to_read


def line(w, net):
    return {"week": w, "in": 100.0, "out": 100.0 + net}


def test_last_years_season_is_seen_before_it_comes():
    series = [line(w, 300 if -44 <= w <= -42 else 0) for w in range(-55, 4)]
    path = need_path(series, 1000, 4, 10)
    assert path[:4] == [1000] * 4 and path[6] == 1900 and max(path) == 1900       # weeks 8 to 10


def test_a_new_pace_is_carried_on_and_fades_and_interest_is_added():
    series = [line(w, 200 if w >= 0 else 0) for w in range(-8, 4)]
    assert need_path(series, 1000, 4, 6) == [1200, 1400, 1600, 1800, 1900, 2000]
    assert need_path([line(w, 0) for w in range(0, 4)], 1000, 4, 2, interest_pct=1) == [1010, 1020.1]


def test_one_large_payment_a_year_ago_is_not_read_as_a_pace():
    series = [line(w, -5000 if w == -45 else 0) for w in range(-55, 10)]
    assert need_path(series, 1000, 10, 4) == [1000] * 4


def test_too_little_known_gives_no_forecast():
    assert need_path([line(3, 50)], 1000, 4, 5) == [] and need_path([], 1000, 4, 5) == []


def test_recent_weeks_and_last_years_coming_weeks_are_read_within_what_exists():
    weeks = weeks_to_read(2, 3, 26, 4, -50)
    assert weeks[:1] == [-50] and -26 in weeks and -25 not in weeks and weeks[-3:] == [-1, 0, 1]


def test_a_seasons_purchases_are_not_read_as_a_pace_that_goes_on():
    def week(w):
        season = {"out: Opening stock": 1500.0} if w % 52 in (6, 7, 8) else {}
        who = {"out: Goods": 100.0, "in: Shops": 100.0, **season}
        return {"week": w, "who": who, "in": 100.0, "out": sum(v for k, v in who.items() if k.startswith("out"))}
    for now in (8, 9, 10):
        assert max(need_path([week(w) for w in range(-55, now)], 1000, now, 10)) <= 1000 + 1500 * max(0, 9 - now)


def with_new_line(name, paid):
    """A steady account at week 10 with one more line, never seen before, in the weeks of `paid`."""
    return [{"week": w, "who": {"out: Goods": 100.0, "in: Shops": 100.0, **({name: paid[w]} if w in paid else {})}} for w in range(-55, 10)]


def test_a_new_cost_that_ended_is_not_carried_on():
    assert pace(with_new_line("out: Roof repair", {6: 400.0, 7: 400.0, 8: 400.0}), 10, 4) == 0
    assert pace(with_new_line("out: New rent", {6: 400.0, 7: 400.0, 8: 400.0, 9: 400.0}), 10, 4) == 400


def test_a_new_payer_counts_once_it_has_paid_two_weeks_running():
    assert pace(with_new_line("in: New buyer", {8: 300.0, 9: 500.0}), 10, 4) == -300
    assert pace(with_new_line("in: New buyer", {9: 500.0}), 10, 4) == 0
