from conftest import ev, judgment, tick
from credit_desk.escalation import node
from credit_desk.escalation.override_log import all_overrides
from credit_desk.schemas import Allocation, GuardVerdict


def setup():
    allocs = [Allocation(subject_id="B01", action="set_limit", judgment_id="j1", amount=7400, old_limit=6000, drawn=5000),
              Allocation(subject_id="B02", action="set_limit", judgment_id="j2", amount=6100, old_limit=6000, drawn=5000)]
    verdicts = [GuardVerdict(subject_id=a.subject_id, action="set_limit", judgment_id=a.judgment_id, allowed=True, amount=a.amount,
                             needs_human=a.subject_id == "B01", reason="a check asked for a person")
                for a in allocs]
    js = [judgment("B01", 7400, conf=0.9), judgment("B02", 6100, conf=0.3)]
    return {"tick": tick(), "week": 1, "allocations": allocs, "verdicts": verdicts, "judgments": js, "events": []}


def test_only_what_the_guard_marks_is_held_not_big_or_unsure_raises(ctx):
    out = node(setup(), ctx)
    assert sorted(e.subject_id for e in out["escalations"]) == ["B01"]
    assert "overrides" not in out                                  # add-on is off


def test_override_log_addon_when_on(ctx):
    ctx.settings["features"]["override_log"] = True
    out = node(setup(), ctx)
    esc_id = out["escalations"][0].escalation_id
    answer = ev("h1", kind="human_decision", escalation_id=esc_id, choice="hold", why="officer knows the buyer is late")
    out2 = node({**setup(), "verdicts": [], "events": [answer]}, ctx)
    rec = out2["overrides"][0]
    assert (rec.desk_decision, rec.human_choice) == ("set_limit", "hold")
    assert [o.escalation_id for o in all_overrides(ctx)] == [esc_id]


def test_a_full_size_raise_is_sent_whatever_its_rounding(ctx):
    from conftest import desk
    from credit_desk.allocator import node as allocate
    from credit_desk.guard import node as guard
    from credit_desk.schemas import Signals

    for limit in (4839, 5000, 5891, 7153):
        st = {"week": 1, "desk": desk(("B01", limit, limit - 100), funds=50000), "judgments": [judgment("B01", limit, conf=0.9)],
              "signals": [Signals(subject_id="B01", need_path=[limit * 2] * 3)]}
        st.update(allocate(st, ctx))
        st.update(guard(st, ctx))
        assert st["verdicts"][0].amount > limit * 1.2 and node(st, ctx)["escalations"] == []
