from conftest import desk, tick
from credit_desk.judge import node
from credit_desk.judge.explain import clean
from credit_desk.schemas import ZombieFlag


def state(**kw):
    return {"tick": tick(), "week": 1, "desk": desk(("B01", 6000, 5200), ("B02", 4000, 1000)),
            "records": {b: {"file": {"notes": "x"}} for b in ("B01", "B02")}, **kw}


def good(user):
    ids = user["record_ids_you_may_cite"]
    return {"decision": "raise", "proposed_limit": 6300, "can_repay": "yes", "outlook_pct": 8, "visit_value": 0.1,
            "rationale": "Raise: steady money in.", "cited_record_ids": ids[:2] + ["made-up"], "confidence": 0.8}


def test_no_model_holds_in_code_and_never_raises(ctx):
    out = node(state(zombies=[ZombieFlag(subject_id="B02", reason="x")]), ctx)
    j = {x.subject_id: x for x in out["judgments"]}
    assert j["B01"].proposed_limit == 6000 and j["B01"].source == "fallback"
    assert j["B02"].proposed_limit == 4000 and j["B02"].decision == "hold"     # flagged: its outlook says so, its limit stays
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


def test_the_case_shows_the_warning_signs_cites_only_what_was_read_and_cuts_nothing(ctx):
    from conftest import desk
    from credit_desk.judge.node import build_case

    d = desk(("B01", 5000, 5200))
    d.row("B01").weeks_over, d.row("B01").waiting, d.row("B01").security = 3, 400, "none"
    st = {"week": 1, "desk": d, "records": {"B01": {"file": {"notes": "x"}, "statement": {"error": "refused"}}},
          "pages": {"handbook": "h" * 5000, "closed-files": "c" * 5000, "market": {"error": "timed out"}}}
    case, ids = build_case(st, "B01", ctx)
    assert (case["desk_row"]["weeks_over"], case["desk_row"]["waiting"], case["desk_row"]["security"]) == (3, 400, "none")
    assert ids == ["desk:w1", "file:B01", "page:handbook", "page:closed-files"]
    assert len(case["handbook"]) == len(case["closed_files"]) == 5000


def test_a_borrower_that_left_the_bank_costs_no_call_and_is_filed_low(ctx, fake_llm):
    ctx.llm = fake_llm(fn=good)
    st = state()
    st["desk"].row("B01").status = "left the bank"
    j = {x.subject_id: x for x in node(st, ctx)["judgments"]}
    assert j["B01"].outlook_pct == 1 and j["B01"].can_repay == "unsure"
    assert [c["user"]["borrower_id"] for c in ctx.llm.calls] == ["B02"]


def test_the_judge_is_not_shown_the_chance_it_gave_last_week(ctx):
    from credit_desk.judge.node import build_case
    from credit_desk.memory.node import remember

    st = state()
    assert build_case(st, "B01", ctx)[0]["last_week_note"] is None
    remember(ctx, "notes", "B01", {"week": 1, "limit_sent": 900, "decision": "hold", "outlook_pct": 64.0, "why": "a payer is late", "flags": []})
    assert build_case(st, "B01", ctx)[0]["last_week_note"] == {"week": 1, "limit_sent": 900, "decision": "hold", "why": "a payer is late", "flags": []}
