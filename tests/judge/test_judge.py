from conftest import tick

from credit_desk.judge import node
from credit_desk.judge.explain import clean
from credit_desk.schemas import Discrepancy

CASE = {"tick": tick("t1"), "discrepancies": [Discrepancy(discrepancy_id="d", subject_id="S1", field="f",
                                                            values=[1, 2], record_ids=["r1", "r2"])]}


def test_no_cases_no_call(ctx, fake_llm):
    ctx.llm = fake_llm()
    assert node({"tick": tick()}, ctx) == {"judgments": []}
    assert ctx.llm.calls == []


def test_keeps_only_cited_ids_from_the_case(ctx, fake_llm):
    ctx.llm = fake_llm([{"decision": "review", "rationale": "x", "cited_record_ids": ["r1", "zz"], "confidence": 0.7}])
    out = node(CASE, ctx)
    j = out["judgments"][0]
    assert j.cited_record_ids == ["r1"] and j.borrower_explanation is None
    assert "borrower_explanation" not in ctx.llm.calls[0]["schema"]["properties"]


def test_answer_without_case_ids_is_dropped(ctx, fake_llm):
    ctx.llm = fake_llm([{"decision": "x", "rationale": "", "cited_record_ids": ["zz"], "confidence": 1}])
    out = node(CASE, ctx)
    assert out["judgments"] == [] and out["errors"]


def test_borrower_explanation_addon_when_on(ctx, fake_llm):
    ctx.settings["features"]["borrower_explanation"] = True
    ctx.llm = fake_llm([{"decision": "lower", "rationale": "", "cited_record_ids": ["r1"], "confidence": 0.9,
                         "borrower_explanation": "Your limit dropped because two payments came late (r1). Extra."}])
    j = node(CASE, ctx)["judgments"][0]
    assert j.borrower_explanation == "Your limit dropped because two payments came late."


def test_clean_strips_ids():
    assert clean("Paid late r2, twice.", ["r2"]) == "Paid late, twice."
