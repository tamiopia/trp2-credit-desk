"""When the desk asks for security: every condition on its own, and what is read from the run's pages."""
import pytest

from conftest import desk, judgment, tick
from credit_desk.memory.node import remember
from credit_desk.rules import about_security, learn
from credit_desk.schemas import Signals
from credit_desk.security import reasons_against

HANDBOOK = "Stock registered at least two weeks earlier raises that part by about twelve points in a hundred."
CLOSED = "1. A mill. Sales down by a half for nine weeks. Recovered 20%.\n2. A tailor. Vehicles registered in week 2. Sales down by about a fifth for six weeks."


def lost(ctx, week=3, handbook=HANDBOOK, closed=CLOSED, name="B02", sales=50.0, path=(5200, 5600, 6500), **row):
    """A loan for which all conditions hold, unless the test changes one."""
    learn(ctx, handbook, closed)
    d = desk(("B01", 6000, 5000), ("B02", 6000, 2000), week=week)
    for b in d.borrowers:
        b.name = f"{b.borrower_id} Trading"
    for k, v in row.items():
        setattr(d.row("B01"), k, v)
    weeks = [{"week": w, "in": 50, "out": 90, "who": {f"out: {name}": 40}} for w in range(week - 4, week)]
    return {"tick": tick("t", week), "week": week, "desk": d, "records": {"B01": {"statement": {"weeks": weeks}}},
            "signals": [Signals(subject_id="B01", inflow_recent=sales, need_path=list(path))],
            "judgments": [judgment("B01", 6000, outlook=60, can_repay="no", cited_record_ids=["statement:B01:w3"])]}


def test_it_is_asked_when_every_condition_holds(ctx):
    assert reasons_against("B01", lost(ctx), ctx) == []


@pytest.mark.parametrize("change,why", [
    (dict(path=(5200, 4900, 6500)), "forecast"),                 # it pays back at some point
    (dict(path=(5200, 5300, 5400)), "forecast"),                 # it stays inside its limit
    (dict(path=()), "forecast"),                                 # nothing to forecast from
    (dict(weeks_over=3), "could stop in 1 weeks"),
    (dict(week=25), "could stop in 1 weeks"),                    # valued next week
    (dict(sales=800.0), "of sales"),
    (dict(name="B02 Trading"), "regularly pays B02"),
    (dict(handbook=""), "isn't stated"),
    (dict(closed="Nothing on security here."), "isn't known"),
    (dict(security="registered"), "already"),
    (dict(status="stopped trading"), "closed"),
])
def test_one_missing_condition_is_enough_not_to_ask(ctx, change, why):
    no = reasons_against("B01", lost(ctx, **change), ctx)
    assert any(why in r for r in no), no


@pytest.mark.parametrize("kw", [dict(can_repay="unsure"), dict(can_repay="yes"), dict(source="fallback"), dict(cited_record_ids=[])])
def test_the_judge_has_to_say_no_and_cite_records(ctx, kw):
    st = lost(ctx)
    st["judgments"] = [judgment("B01", 6000, outlook=95, **{"can_repay": "no", "cited_record_ids": ["desk:w3"], **kw})]
    assert reasons_against("B01", st, ctx) == ["the judge doesn't say the loan can't be repaid from the business"]


def test_a_plain_failing_sign_needs_no_word_from_the_judge_but_still_time_a_gain_and_no_harm_to_others(ctx):
    remember(ctx, "signs", "B01", {"kind": "failing"})
    unsure = [judgment("B01", 5000, outlook=95, can_repay="yes")]
    ask = lambda **kw: reasons_against("B01", {**lost(ctx, **{"path": (), "sales": 800.0, **kw}), "judgments": unsure}, ctx)  # noqa: E731
    assert ask() == []
    assert "could stop" in ask(weeks_over=3)[0]
    assert "regularly pays B02" in ask(name="B02 Trading")[0]
    assert "isn't stated" in ask(handbook="")[0]
    remember(ctx, "signs", "B01", {"kind": "sound"})
    assert len(ask()) == 3                                       # the judge, the forecast and the cost in sales count again


def test_a_limit_we_cut_does_not_make_the_loan_a_lost_one(ctx):
    st = lost(ctx, limit=5100.0, path=(5200, 5300, 5500))
    remember(ctx, "first_limit", "B01", {"limit": 6000.0})
    assert any("forecast" in r for r in reasons_against("B01", st, ctx))


def test_a_supplier_that_stopped_or_was_paid_once_does_not_count(ctx):
    st = lost(ctx, name="B02 Trading")
    st["desk"].row("B02").status = "stopped trading"
    assert reasons_against("B01", st, ctx) == []
    st = lost(ctx, name="B02 Trading")
    for line in st["records"]["B01"]["statement"]["weeks"][1:]:
        line["who"] = {}
    assert reasons_against("B01", st, ctx) == []


@pytest.mark.parametrize("handbook,closed,want", [
    (HANDBOOK, CLOSED, {"gain_pct": 12, "lead_weeks": 2, "sales_fall_pct": 20, "sales_fall_weeks": 6}),
    ("Vehicles registered four weeks before add 8%\nto what comes back.", "Stock was registered. Receipts fell by 30% for 3 weeks.",
     {"gain_pct": 8, "lead_weeks": 4, "sales_fall_pct": 30, "sales_fall_weeks": 3}),
    ("", "", {}), ("Security is entered in the public register.", "A mill. Sales down by a half for nine weeks.", {}),
])
def test_gain_and_harm_are_read_from_the_runs_pages(handbook, closed, want):
    assert about_security(handbook, closed) == want


def test_rules_json_says_when_a_figure_is_not_stated(ctx):
    assert learn(ctx, "", "")["security.gain_pct"] == {"value": None, "fallback": None, "from": "not stated"}
