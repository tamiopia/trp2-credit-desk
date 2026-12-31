from credit_desk.schemas import Fact, Signals
from credit_desk.zombie import node


def test_falling_money_in_with_rising_drawn_is_flagged(ctx):
    sig = [Signals(subject_id="B01", inflow_trend_pct=-30, drawn_change=400, use_pct=80, record_ids=["st"]),
           Signals(subject_id="B02", inflow_trend_pct=5, drawn_change=-100, use_pct=50, record_ids=["st"]),
           Signals(subject_id="B03", inflow_trend_pct=0, drawn_change=0, use_pct=99, record_ids=["st"])]
    facts = [Fact(fact_id="x", subject_id="B02", field="closed", value=True, record_ids=["visit:B02:w1"], source="notes_reader")]
    out = node({"week": 2, "signals": sig, "facts": facts}, ctx)["zombies"]
    assert sorted(z.subject_id for z in out) == ["B01", "B02", "B03"]
    assert "down -30" in next(z.reason for z in out if z.subject_id == "B01")
