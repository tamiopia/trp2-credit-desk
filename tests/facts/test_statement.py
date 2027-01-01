"""Statement rows as the run gives them: one text per payment, weeks from 1 on read on their own."""
import pytest

from credit_desk.facts.node import statement_series
from credit_desk.facts.reader import read_statement
from credit_desk.facts.statement import payments, spans, weekly
from credit_desk.rules import read_apart_from
from credit_desk.tools.mcp import McpError

ROWS = ["-1|in|Shop sales|120", "-1|out|Wages|80", "0|in|Shop sales|100", "0|in|Abc Stores|40", "0|out|Stock|200"]


def test_text_rows_become_one_line_per_week():
    lines, bad = weekly({"note": "x", "rows": ROWS}, (-3, 0))
    assert bad == 0 and [(r["week"], r["in"], r["out"]) for r in lines] == [(-1, 120, 80), (0, 140, 200)]
    assert lines[1]["who"] == {"in: Shop sales": 100, "in: Abc Stores": 40, "out: Stock": 200}


@pytest.mark.parametrize("rows", [
    ["Wages;80;-1;debit", "Shop sales;120;-1;credit", "Shop sales;1,400;0;credit"],
    [{"period": -1, "type": "out", "party": "Wages", "sum": 80}, {"period": -1, "type": "in", "party": "Shop sales", "sum": 120},
     {"period": 0, "type": "in", "party": "Shop sales", "sum": 1400}],
])
def test_other_orders_and_separators_are_told_by_content(rows):
    got, bad = payments({"lines": rows}, (-4, 0))
    assert bad == 0 and {(p["week"], p["way"], p["who"], p["amount"]) for p in got} == {
        (-1, "out", "Wages", 80), (-1, "in", "Shop sales", 120), (0, "in", "Shop sales", 1400)}


def test_rows_that_cant_be_read_are_counted():
    assert payments({"rows": ["closed", "see branch"]}, (0, 1)) == ([], 2)
    got, bad = payments({"rows": [*ROWS, "0|in|No amount|", "smudged"]}, (-3, 0))
    assert len(got) == 5 and bad == 2


def test_one_object_per_week_still_reads():
    s = statement_series({"weeks": [{"week": 1, "credits": 5, "debits": 7, "balance_owed": 90}]})
    assert (s[0]["in"], s[0]["out"], s[0]["drawn"]) == (5, 7, 90)


def test_spans_keep_to_the_most_weeks_and_never_cross_the_split():
    assert spans(list(range(-9, 4)), 8, 1) == [(-9, -2), (-1, 0), (1, 3)]
    assert read_apart_from("History starts at week -59; weeks from 1 on are read on their own.") == 1


class Tool:
    def __init__(self, answer):
        self.answer, self.asked = answer, []

    def call(self, name, borrower, from_week, to_week):
        self.asked.append((from_week, to_week))
        return self.answer(from_week, to_week)


def _rows(a, b):
    return {"rows": [f"{w}|{d}|X|{10 + w}" for w in range(a, b + 1) for d in ("in", "out")]}


def test_the_part_an_answer_leaves_out_is_asked_for_alone():
    t = Tool(lambda a, b: _rows(a, 0) if a <= 0 < b else _rows(a, b))
    account, _, wrong = read_statement(t, "S1", {}, 4, 7, {"weeks": 8}, None)
    assert sorted(account) == [-3, -2, -1, 0, 1, 2, 3] and not wrong and t.asked == [(-3, 3), (1, 3)]
    t.asked.clear()                     # next week only the new week is read
    assert sorted(read_statement(t, "S1", account, 5, 7, {"weeks": 8}, None)[0])[-1] == 4 and t.asked == [(4, 4)]


def test_empty_and_unreadable_answers_are_failures():
    assert read_statement(Tool(lambda a, b: {"rows": []}), "S1", {}, 4, 8, {"weeks": 8}, 1)[2] == ["no account rows"]
    assert "rows that can't be read" in read_statement(Tool(lambda a, b: {"rows": ["?"]}), "S1", {}, 4, 8, {"weeks": 8}, 1)[2]


def test_a_refusal_for_length_is_met_with_shorter_spans_once():
    def answer(a, b):
        if b - a + 1 > 3:
            raise McpError("refused: one_to_three_weeks", code="one_to_three_weeks")
        return _rows(a, b)
    t, allowed = Tool(answer), {"weeks": 8}
    account, _, wrong = read_statement(t, "S1", {}, 9, 8, allowed, 1)
    assert sorted(account) == list(range(1, 9)) and not wrong and allowed["weeks"] == 3
    assert sum(b - a + 1 > 3 for a, b in t.asked) == 1
