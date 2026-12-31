from credit_desk.memory import forget, recall, remember, search


def test_remember_recall_search_forget(ctx):
    remember(ctx, "notes", "k1", {"v": 1})
    remember(ctx, "notes", "k2", {"v": 2})
    assert recall(ctx, "notes", "k1") == {"v": 1}
    assert sorted(x["v"] for x in search(ctx, "notes")) == [1, 2]
    forget(ctx, "notes", "k1")
    assert recall(ctx, "notes", "k1") is None
