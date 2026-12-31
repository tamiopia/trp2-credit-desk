from conftest import ev, tick

from credit_desk.intake import node
from credit_desk.memory import remember


def test_marks_duplicates_in_tick_and_from_memory(ctx):
    remember(ctx, "ledger", "old", {"event_id": "old"})
    out = node({"tick": tick("t1", ev("a"), ev("a"), ev("old"), ev("b"))}, ctx)
    assert [e.event_id for e in out["events"]] == ["a", "b"]
    assert [x.duplicate for x in out["ledger"]] == [False, True, True, False]
