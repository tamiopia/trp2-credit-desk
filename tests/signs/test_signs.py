import pytest
from conftest import desk, judgment
from credit_desk import signs
from credit_desk.allocator import node as allocate
from credit_desk.facts.notes_reader import read_papers
from credit_desk.llm import LLMResult
from credit_desk.memory.node import remember


def rows(pay, weeks=range(-11, 2)):
    """One statement: pay(week) gives (way, other party, amount) for each payment."""
    return {"rows": [f"{w}|{way}|{who}|{v}" for w in weeks for way, who, v in pay(w)]}


def state(pay, asks=0, limit=6000, drawn=5000, week=2, funds=20000, **kw):
    d = desk(("B01", limit, drawn), funds=funds)
    d.week = week
    return {"week": week, "desk": d, "records": {"B01": {"statement": rows(pay, range(-11, week)), "file": {"asks_for": asks}}}, **kw}


def plain(w):
    return [("in", "Counter sales", 500), ("out", "Wages and rent", 200), ("out", "Goods for resale", 300)]


def saw(ctx, text, week=1):
    remember(ctx, "visits", "B01", {"week": week, "result": {"seen": text}})


def judged(ctx, st, outlook=40, **kw):
    return signs.apply(st, ctx, [judgment("B01", st["desk"].row("B01").limit, outlook=outlook, **kw)])[0]


def test_the_same_sums_in_and_out_with_one_company_is_a_failing_sign(ctx):
    st = state(lambda w: [*plain(w), ("in", "A Trading", 700), ("out", "A Trading", 720)])
    j = judged(ctx, st, 12)
    assert j.outlook_pct >= 90 and j.proposed_limit == 5000 and "A Trading" in j.rationale and "statement:B01:w2" in j.cited_record_ids
    st["records"]["B01"]["statement"] = rows(plain)                 # a sign in the account doesn't wear off
    assert judged(ctx, st, 12).outlook_pct >= 90


def test_a_customer_paid_back_now_and_then_is_ordinary_trade(ctx):
    assert judged(ctx, state(lambda w: [*plain(w), ("in", "A Trading", 700), *([("out", "A Trading", 690)] if w > -1 else [])]), 12).outlook_pct == 12


def test_walk_in_sales_going_down_month_after_month_are_a_failing_sign(ctx):
    cfg = ctx.policy["signs"]
    def series(month):                                              # month(0) is the last one; a year ago they were 1,000
        return [{"week": w, "who": {"in: Counter sales": 1000 if w < -25 else month((1 - w) // 4), "in: A builder": 400}}
                for w in [*range(-55, -25), *range(-11, 2)]]
    assert signs.walk_ins_fall(series(lambda m: 700 + 40 * m), 2, cfg)
    assert not signs.walk_ins_fall(series(lambda m: 700), 2, cfg)               # low but steady
    assert not signs.walk_ins_fall(series(lambda m: 960 + 10 * m), 2, cfg)      # hardly less than a year ago
    assert not signs.walk_ins_fall(series(lambda m: 700 + 150 * m), 2, cfg)     # it has only just begun: stocking up does that too
    assert not signs.walk_ins_fall([], 2, cfg)


@pytest.mark.parametrize("seen, kind", [
    ("Yard full. The owner shows approved certificates.", "sound"), ("The bank slip of the buyer's advance is in the office.", "sound"),
    ("The owner shows certificates. The last one isn't countersigned.", "failing"), ("The papers were not approved.", "failing"),
    ("Shop calm.", None)])
def test_what_the_officer_saw_of_the_papers(ctx, seen, kind):
    saw(ctx, seen)
    st = state(plain)
    j = judged(ctx, st)
    assert signs.kind(ctx, "B01") == kind
    assert j.outlook_pct == {"sound": 10, "failing": 95, None: 40}[kind]


def test_the_model_reads_only_a_note_the_word_lists_do_not_fit(ctx):
    asked = []

    class Reader:
        def complete_json(self, user, **kw):
            asked.append(user["note"])
            return LLMResult(data={"papers": "promised"}, model="m", tokens_in=1, tokens_out=1, cost_usd=0.0)

    ctx.llm = Reader()
    for note in ("The owner shows approved certificates.", "The last one isn't countersigned.", "A letter from the buyer is on the desk."):
        said, _ = read_papers(note, ctx)
    assert asked == ["A letter from the buyer is on the desk."] and said == "promised"


def test_a_borrower_with_approved_papers_keeps_its_room_when_money_is_short(ctx):
    d = desk(("B01", 7000, 5000), ("B02", 7000, 5000), funds=12000)
    js = [judgment("B01", 7000, outlook=48), judgment("B02", 7000, outlook=20)]
    st = {"week": 1, "desk": d, "records": {}, "judgments": js}
    before = {a.subject_id: a.amount for a in allocate(st, ctx)["allocations"]}
    saw(ctx, "The owner shows approved certificates.")
    after = {a.subject_id: a.amount for a in allocate({**st, "judgments": signs.apply(st, ctx, js)}, ctx)["allocations"]}
    assert before["B01"] < after["B01"]


def test_one_whose_main_customer_is_going_gets_a_tenth_first_and_its_account_decides(ctx):
    def going(w):
        return [*plain(w), ("in", "Big customer", 1000 if w < -11 else max(300, 700 - 30 * (w + 11)))]
    weeks = lambda last: [*range(-55, -25), *range(-11, last)]
    st = state(plain, asks=10000)
    def limit():
        js = signs.apply(st, ctx, [judgment("B01", st["desk"].row("B01").limit, outlook=20)])
        return allocate({**st, "judgments": js}, ctx)["allocations"][0]
    assert limit().amount == 6000                                   # its customers pay as before: nothing to prove
    st["records"]["B01"]["statement"] = rows(going, weeks(2))
    first = limit()
    assert first.amount == 7000 and "first step" in first.note
    remember(ctx, "first_step", "B01", {"week": 2})
    st["desk"].row("B01").limit, st["desk"].row("B01").drawn, st["week"] = 7000.0, 5500.0, 4
    assert limit().amount == 5500                                   # once only, until its account shows something
    for new, kind in (("Delivery vans and drivers", "sound"), ("Cash withdrawn at head office", "failing")):
        st["records"]["B01"]["statement"] = rows(lambda w: [*going(w), *([("out", new, 400)] if w > 2 else [])], weeks(4))
        js = signs.apply(st, ctx, [judgment("B01", 6000, outlook=50)])
        assert signs.kind(ctx, "B01") == kind and (js[0].outlook_pct >= 90) == (kind == "failing")


def test_whose_main_payer_stopped_paying(ctx):
    cfg = ctx.policy["signs"]
    line = lambda w, v: {"week": w, "who": {"in: The ministry": v, "in: Counter sales": 300}}
    assert signs.waits_on_a_payer([line(w, 900 if w < -3 else 150) for w in range(-11, 1)], 1, cfg)
    assert not signs.waits_on_a_payer([line(w, 900 if w < -3 else 700) for w in range(-11, 1)], 1, cfg)
    assert not signs.waits_on_a_payer([], 1, cfg)


def test_the_first_step_is_remembered_once_it_is_sent_and_other_raises_are_not(ctx):
    from credit_desk.memory.node import recall
    from credit_desk.schemas import ScheduledAction
    from credit_desk.scheduler.node import send
    from credit_desk.tools import FakeDesk

    ctx.tools = FakeDesk(seed=1, n=2)
    ctx.tools._t_set_limit = lambda **_: {"ok": True}
    remember(ctx, "step_due", "B01", {"week": 2})
    for b in ("B01", "B02"):
        send(ScheduledAction(action_id=b, subject_id=b, action="set_limit", run_at_tick="w2", idempotency_key=b, amount=7000.0, reason="room",
                             args={"from": 6000.0, "standing": "healthy"}), ctx)
    assert recall(ctx, "first_step", "B01") == {"week": 2} and recall(ctx, "first_step", "B02") is None
