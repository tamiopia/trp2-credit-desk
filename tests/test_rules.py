import pytest
from langgraph.store.memory import InMemoryStore

from conftest import tick
from credit_desk.facts.node import node as facts_node, statement_weeks
from credit_desk.graph import make_context
from credit_desk.rules import from_handbook, learn, most_weeks, shorter
from credit_desk.tools import DeskTools, FakeDesk
from credit_desk.tools.mcp import McpError


def test_the_handbooks_numbers_go_over_the_fallbacks_and_an_unstated_rule_keeps_its_own(ctx):
    text = ("Funds are trimmed for each harsh step after the third\nwithin six weeks. A harsh step is a limit more than 4.5% under the "
            "old limit. Visits: three a week. Outlook: filed by the close of weeks 3, 7 and 12.")
    says = learn(ctx, text)
    assert ctx.policy["moves"]["harsh_max"] == 3 and ctx.policy["moves"]["harsh_window_weeks"] == 6
    assert ctx.policy["moves"]["harsh_step_pct"] == 4.5 and ctx.policy["officer"]["visits_per_week"] == 3
    assert ctx.policy["outlook"]["weeks"] == [3, 7, 12] and ctx.policy["outlook"]["base_rate_pct"] == 15
    assert ctx.policy["allocation"]["stops_after_weeks_over"] == 5
    assert says["moves.harsh_max"]["from"] == "handbook" and says["allocation.stops_after_weeks_over"]["from"] == "config"


def test_a_handbook_that_changes_during_the_run_changes_the_rules_and_a_dropped_one_goes_back_to_config(ctx):
    before = ctx.policy["moves"]["harsh_max"]
    learn(ctx, "Funds are trimmed for each harsh step after the fourth within six weeks. Visits: three a week.")
    assert ctx.policy["moves"]["harsh_max"] == 4
    says = learn(ctx, "Visits: one a week.")
    assert ctx.policy["officer"]["visits_per_week"] == 1 and ctx.policy["moves"]["harsh_max"] == before
    assert says["moves.harsh_max"] == {"value": before, "fallback": before, "from": "config"}


def test_a_page_that_states_nothing_or_nonsense_changes_nothing():
    assert from_handbook("") == from_handbook("Visits: 900 a week. Outlooks matter.") == {}


@pytest.mark.parametrize("text,weeks", [("one_to_eight_weeks", 8), ("Reads up to 12 weeks of the account", 12), ("at most six weeks", 6),
                                       ("1 to 4 weeks at a time", 4), ("The account, week by week", None)])
def test_the_most_weeks_a_tool_gives_is_read_from_its_words(text, weeks):
    assert most_weeks(text) == weeks


def test_a_shorter_span_is_tried_only_when_length_was_the_trouble():
    assert shorter(12, "one_to_eight_weeks") == 8 and shorter(12, "span_too_long") == 6
    assert shorter(12, "file_closed") is None and shorter(1, "too many weeks") is None


@pytest.mark.parametrize("most,says,first,then", [(5, "", 8, 5), (10, "Up to ten weeks at a time.", 10, 10)])
def test_the_desk_finds_out_how_many_weeks_it_may_read(settings, most, says, first, then):
    desk, plain, spans = FakeDesk(seed=2), None, []
    plain = desk._t_read_statement

    def read(borrower, from_week, to_week, **_):
        n = to_week - from_week + 1
        spans.append(n)
        if n > most:
            raise McpError("refused", code=f"one_to_{most}_weeks")
        half = (from_week + to_week) // 2                 # the fake desk itself gives eight at most
        a = plain(borrower, from_week, half)
        b = plain(borrower, half + 1, to_week) if half < to_week else {}
        k = next(k for k, v in a.items() if isinstance(v, list))
        return {**a, k: a[k] + b.get(k, [])}
    desk._t_read_statement, desk.says = read, lambda logical: says
    ctx = make_context(settings, store=InMemoryStore(), tools=desk)
    for w in (1, 2):
        desk.advance()
        out = facts_node({"tick": tick(f"t{w}", w)}, ctx)
        assert "errors" not in out and out["signals"][0].weeks_seen == 8 + w
        assert spans[0] == (first if w == 1 else 1)            # once read, only the week that closed since is asked for
        assert w > 1 or max(spans[10:]) <= then
        spans.clear()
    assert statement_weeks(ctx) == then


def test_what_a_tool_says_about_itself_is_kept():
    tools = DeskTools("http://127.0.0.1:1/mcp", "t")
    tools.client.list_tools_full = lambda: [{"name": "credit_read_statement", "description": "The account.",
                                             "inputSchema": {"properties": {"from_week": {"description": "At most six weeks."}}}}]
    tools.discover()
    assert most_weeks(tools.says("read_statement")) == 6


def test_quarter_interest_and_supplier_rules_are_read():
    found = from_handbook("The desk sets limits for ten weeks. The book is then left as it stands for another six weeks and valued. "
                          "Interest is 0.5% a week on what is drawn. It first keeps its suppliers waiting, up to about a fifth of its opening limit.")
    assert found == {("quarter", "weeks"): 10, ("quarter", "weeks_after"): 6, ("quarter", "interest_week_pct"): 0.5,
                     ("allocation", "suppliers_wait_pct"): 20.0}
