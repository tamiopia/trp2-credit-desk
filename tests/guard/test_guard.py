from conftest import desk, judgment
from credit_desk.guard import node
from credit_desk.schemas import Allocation, Group


def alloc(bid, amount, old, drawn, prio=0):
    return Allocation(subject_id=bid, action="set_limit", judgment_id=f"w1:{bid}", amount=amount, old_limit=old, drawn=drawn, priority=prio)


def run(ctx, allocs, d, js=(), groups=()):
    out = node({"week": 1, "desk": d, "allocations": allocs, "judgments": list(js), "groups": list(groups)}, ctx)
    return {v.subject_id: v for v in out["verdicts"]}


def test_a_big_raise_inside_the_funds_and_the_cap_goes_through(ctx):
    v = run(ctx, [alloc("B01", 9000, 6000, 5000)], desk(("B01", 6000, 5000), funds=20000, capital=40000))["B01"]
    assert v.amount == 9000 and not v.corrected


def test_a_limit_over_the_central_bank_cap_is_cut(ctx):
    v = run(ctx, [alloc("B01", 7000, 6000, 3000)], desk(("B01", 6000, 3000), capital=20000))["B01"]
    assert v.amount == 5000 and "G-CAP" in v.rule_ids             # 25% of 20,000


def test_a_harsh_step_is_set_to_drawn_unless_the_outlook_is_high(ctx):
    d = desk(("B01", 6000, 5200), ("B02", 6000, 5200))
    v = run(ctx, [alloc("B01", 5100, 6000, 5200), alloc("B02", 5100, 6000, 5200)], d,
            [judgment("B01", 5100, outlook=20), judgment("B02", 5100, outlook=90)])
    assert v["B01"].amount == 5200 and "G-HARSH" in v["B01"].rule_ids
    assert v["B02"].amount == 5100 and not v["B02"].corrected


def test_a_group_is_counted_together_for_the_cap(ctx):
    d = desk(("B01", 4000, 3000), ("B02", 4000, 3000), capital=28000)        # cap 7,000
    v = run(ctx, [alloc("B01", 4000, 4000, 3000), alloc("B02", 4000, 4000, 3000)], d,
            groups=[Group(group_id="G", members=["B01", "B02"])])
    assert v["B01"].amount + v["B02"].amount <= 7000 and any("G-GROUP" in x.rule_ids for x in v.values())


def test_total_funds_are_never_exceeded(ctx):
    d = desk(("B01", 5000, 5000), ("B02", 5000, 1000), funds=10500)
    v = run(ctx, [alloc("B01", 6000, 5000, 5000, prio=0), alloc("B02", 6000, 5000, 1000, prio=1)], d)
    assert sum(max(x.amount, d.row(b).drawn) for b, x in v.items()) <= 10500


def test_corrections_are_written_to_guard_jsonl(ctx, tmp_path):
    from credit_desk.tracing import RunLog

    ctx.runlog = RunLog(tmp_path, "r1")
    run(ctx, [alloc("B01", 9000, 6000, 5000)], desk(("B01", 6000, 5000), capital=28000))
    line = (tmp_path / "r1" / "guard.jsonl").read_text(encoding="utf-8").splitlines()[0]
    assert '"G-CAP"' in line and '"before": 9000' in line


def test_no_harsh_cut_goes_out_when_the_window_is_used_up(ctx):
    from credit_desk.memory.node import remember

    for k in "ab":
        remember(ctx, "harsh", k, {"week": 1})
    v = run(ctx, [alloc("B01", 5100, 6000, 5200)], desk(("B01", 6000, 5200)), [judgment("B01", 5100, outlook=90)])
    assert v["B01"].amount == 5200 and "G-HARSH" in v["B01"].rule_ids
