"""Account statements: one line per week out of whatever rows the tool gives, and which weeks to ask for.

Two kinds of row are understood. An object per week (money in, money out, perhaps the balance), and
one row per payment, as an object or as text with separators ("3|in|A customer|120"). Which column is
the week, the direction, the other party and the amount is told by what the columns hold, not by
their place. A row that can't be read is counted, never skipped in silence.
"""
from __future__ import annotations

import re
from typing import Any

from . import shape

SEPARATORS = ("|", "\t", ";", ",")
IN_WORDS = {"in", "credit", "cr", "received", "receipt", "deposit", "paid in", "money in"}
OUT_WORDS = {"out", "debit", "dr", "paid", "payment", "withdrawal", "paid out", "money out"}
WHOLE = re.compile(r"[+-]?\d+$")
AMOUNT = re.compile(r"[+-]?\d[\d,]*(\.\d+)?$")


def _direction(v: Any) -> str | None:
    w = str(v).strip().lower()
    return "in" if w in IN_WORDS else "out" if w in OUT_WORDS else None


def _rows(raw: Any) -> list:
    """The longest list in the answer: its rows, whatever the list is called."""
    lists = [x for x in shape.walk_lists(raw) if x]
    return max(lists, key=len, default=[])


def _cells(row: Any, sep: str | None) -> list[str]:
    if isinstance(row, str):
        return [c.strip() for c in row.split(sep)] if sep else [row]
    if isinstance(row, dict):
        return [str(v).strip() for v in row.values()]
    if isinstance(row, (list, tuple)):
        return [str(v).strip() for v in row]
    return [str(row)]


def payments(raw: Any, asked: tuple[int, int] | None = None) -> tuple[list[dict[str, Any]], int]:
    """(payments, rows that couldn't be read). asked: the weeks asked for, which tells a week from an amount."""
    rows = _rows(raw)
    texts = [r for r in rows if isinstance(r, str)]
    sep = max(SEPARATORS, key=lambda s: sum(t.count(s) >= 2 for t in texts)) if texts else None
    table = [_cells(r, sep) for r in rows]
    width = max((len(t) for t in table), default=0)
    good = [t for t in table if len(t) == width and any(_direction(c) for c in t)]
    if width < 3 or not good:
        return [], len(rows)
    share = lambda i, test: sum(1 for t in good if test(t[i])) / len(good)  # noqa: E731
    way = max(range(width), key=lambda i: share(i, lambda c: _direction(c) is not None))
    rest = [i for i in range(width) if i != way]
    lo, hi = asked or (-520, 520)
    weeks = [i for i in rest if share(i, lambda c: bool(WHOLE.match(c)) and lo <= int(c) <= hi) >= 0.75]
    if not weeks:
        return [], len(rows)
    wk = weeks[0]
    sums = [i for i in rest if i != wk and share(i, lambda c: bool(AMOUNT.match(c))) >= 0.75]
    if not sums:
        return [], len(rows)
    amt = sums[-1]
    who = next((i for i in rest if i not in (wk, amt)), None)
    out, bad = [], 0
    for t in table:
        ok = len(t) == width and _direction(t[way]) and WHOLE.match(t[wk]) and AMOUNT.match(t[amt])
        if not ok:
            bad += 1
            continue
        out.append({"week": int(t[wk]), "way": _direction(t[way]), "who": t[who] if who is not None else "",
                    "amount": abs(shape.num(t[amt]) or 0.0)})
    return out, bad


def weekly(raw: Any, asked: tuple[int, int] | None = None) -> tuple[list[dict[str, Any]], int]:
    """(one line per week, rows that couldn't be read)."""
    by: dict[int, dict[str, Any]] = {}
    rows = [r for r in shape.find_series(raw) if not any(_direction(v) for v in r.values() if isinstance(v, str))]
    if rows:
        for r in rows:
            wk, wk_k = shape.get_num(r, "week")
            inflow, in_k = shape.get_num(r, "inflow", exclude=[wk_k])
            outflow, out_k = shape.get_num(r, "outflow", exclude=[k for k in (wk_k, in_k) if k])
            drawn, _ = shape.get_num(r, "drawn", exclude=[k for k in (wk_k, in_k, out_k) if k])
            if wk is not None and (inflow is not None or outflow is not None or drawn is not None):
                by[int(wk)] = {"week": int(wk), "in": inflow, "out": outflow, "drawn": drawn, **({"who": r["who"]} if isinstance(r.get("who"), dict) else {})}
        return [by[w] for w in sorted(by)], len(rows) - len(by)
    lines, bad = payments(raw, asked)
    for p in lines:
        w = by.setdefault(p["week"], {"week": p["week"], "in": 0.0, "out": 0.0, "drawn": None, "who": {}})
        w[p["way"]] += p["amount"]
        key = f"{p['way']}: {p['who']}"
        w["who"][key] = w["who"].get(key, 0.0) + p["amount"]
    return [by[w] for w in sorted(by)], bad


def spans(weeks: list[int], most: int, alone_from: int | None = None) -> list[tuple[int, int]]:
    """Weeks to ask for, as runs of at most `most`; none crosses the week from which the tool reads apart."""
    out: list[tuple[int, int]] = []
    for w in sorted(set(weeks)):
        if out and w == out[-1][1] + 1 and w - out[-1][0] < max(1, most) and w != alone_from:
            out[-1] = (out[-1][0], w)
        else:
            out.append((w, w))
    return out
