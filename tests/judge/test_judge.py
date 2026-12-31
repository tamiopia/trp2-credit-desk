from conftest import desk, tick
from credit_desk.judge import node
from credit_desk.judge.explain import clean
from credit_desk.schemas import ZombieFlag


def state(**kw):
    return {"tick": tick(), "week": 1, "desk": desk(("B01", 6000, 5200), ("B02", 4000, 1000)), "records": {}, **kw}


def good(user):
    ids = user["record_ids_you_may_cite"]
    return {"decision": "raise", "proposed_limit": 6300, "ask_security": False, "outlook_pct": 8, "visit_value": 0.1,
            "rationale": "Raise: steady money in.", "cited_record_ids": ids[:2] + ["made-up"], "confidence": 0.8}


def test_no_model_holds_in_code_and_never_raises(ctx):
    out = node(state(zombies=[ZombieFlag(subject_id="B02", reason="x")]), ctx)
    j = {x.subject_id: x for x in out["judgments"]}
    assert j["B01"].proposed_limit == 6000 and j["B01"].source == "fallback"
    assert j["B02"].proposed_limit == 1000 and j["B02"].decision == "cut"      # flagged: unused headroom freed
    assert j["B02"].outlook_pct > j["B01"].outlook_pct


def test_model_answer_keeps_only_ids_from_the_slice(ctx, fake_llm):
    ctx.llm = fake_llm(fn=good)
    j = node(state(), ctx)["judgments"][0]
    assert j.source == "model" and j.proposed_limit == 6300 and "made-up" not in j.cited_record_ids
    assert len(j.cited_record_ids) == 2
    case = ctx.llm.calls[0]["user"]
    assert "funds" not in case["desk_row"] and case["borrower_id"] in ("B01", "B02")   # one borrower, no funds total


def test_answer_citing_nothing_from_the_slice_is_held(ctx, fake_llm):
    ctx.llm = fake_llm(fn=lambda u: {**good(u), "cited_record_ids": ["zz"]})
    out = node(state(), ctx)
    assert all(j.source == "fallback" for j in out["judgments"]) and out["errors"]


def test_borrower_explanation_addon_when_on(ctx, fake_llm):
    ctx.settings["features"]["borrower_explanation"] = True
    ctx.llm = fake_llm(fn=lambda u: {**good(u), "borrower_explanation": "Your limit rose because sales held up (desk:w1). Extra."})
    j = node(state(), ctx)["judgments"][0]
    assert j.borrower_explanation == "Your limit rose because sales held up."
    assert "borrower_explanation" in ctx.llm.calls[0]["schema"]["properties"]


def test_explanation_off_leaves_schema_alone(ctx, fake_llm):
    ctx.llm = fake_llm(fn=good)
    node(state(), ctx)
    assert "borrower_explanation" not in ctx.llm.calls[0]["schema"]["properties"]


def test_clean_strips_ids():
    assert clean("Paid late r2, twice.", ["r2"]) == "Paid late, twice."
