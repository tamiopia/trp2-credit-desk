from conftest import desk, judgment, tick
from credit_desk.memory.node import recall
from credit_desk.tools import FakeDesk
from credit_desk.visits import node


def week_of(week, **visit_values):
    d = desk(*[(b, 6000, 5000) for b in visit_values], week=week)
    js = [judgment(b, 6000, outlook=50, visit_value=v) for b, v in visit_values.items()]
    return {"tick": tick("t", week), "week": week, "desk": d, "judgments": js}


def test_visits_go_to_the_unvisited_before_a_repeat_of_the_same_report(ctx):
    ctx.tools = FakeDesk(seed=1, n=5)
    ctx.tools._t_send_officer = lambda **_: {"seen": "the same as ever"}
    seen = []
    for week in range(1, 7):
        st = week_of(week, **{f"B0{i}": 0.5 if i < 3 else 0.3 for i in range(1, 6)})
        seen.append({a.subject_id for a in node(st, ctx)["visited"]})
    assert all(len(s) == 2 for s in seen[:2]) and seen[0] | seen[1] | seen[2] == {"B01", "B02", "B03", "B04", "B05"}


def test_a_visit_is_made_before_limits_and_the_visited_borrower_is_judged_again(ctx):
    class Judge:
        def __init__(self):
            self.cases = []

        def complete_json(self, model, system, user, schema, name="answer"):
            from credit_desk.llm.client import LLMResult
            self.cases.append(user)
            seen = user.get("officer_visit")
            data = {"decision": "hold", "proposed_limit": 6000, "can_repay": "yes", "outlook_pct": 5 if seen else 60,
                    "visit_value": 0.5, "rationale": "hold", "cited_record_ids": user["record_ids_you_may_cite"][:2],
                    "confidence": 0.7}
            return LLMResult(data=data, model=model, tokens_in=0, tokens_out=0, cost_usd=0.0)

    ctx.tools = FakeDesk(seed=1, n=2)
    ctx.tools._t_send_officer = lambda **_: {"seen": "the payer's approval is in the office"}
    ctx.llm = Judge()
    st = week_of(1, B01=0.9, B02=0.1)
    out = node(st, ctx)
    assert {a.subject_id for a in out["visited"]} == {"B01", "B02"}
    assert recall(ctx, "visits", "B01")
    assert all(j.outlook_pct == 5 for j in out["judgments"])              # what was seen counts this week
