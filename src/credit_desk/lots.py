"""Goods bought in whole lots: when a borrower's next lot is worth room, worked out in code.

The handbook names the goods. A lot that doesn't fit under the limit is skipped with the sale it would have made,
and only skipping one that would have sold at a profit costs the borrower some of its worth. So room for lots is asked
  for one that buys all year   when what its last lots sold for, over what a lot costs at this week's market price, is above 1
  for one that buys in season  when its buyer has paid an advance, as its account or the officer's note shows (the coffee
                               house in the closed files had none)
Its other bills are counted apart, so that they can be met without paying for lots nobody should buy.
"""
from __future__ import annotations

import re
from statistics import mean, pstdev
from typing import Any

from .facts import shape
from .forecast import YEAR

WHOLE_LOTS = re.compile(r"([\w ]+?) (?:is|are) bought in whole lots", re.I)


def goods(handbook: str) -> list[str]:
    m = WHOLE_LOTS.search(re.sub(r"\s+", " ", handbook or ""))
    return [g.split()[-1].lower() for g in re.split(r" and |,", m.group(1)) if g.split()] if m else []


def prices(market: Any) -> dict[int, float]:
    """Week to price index, from whatever list the market page holds."""
    for rows in shape.walk_lists(market):
        got = {}
        for r in rows if isinstance(rows, list) else []:
            if isinstance(r, dict) and isinstance(r.get("week"), (int, float)):
                other = [v for k, v in r.items() if k != "week" and isinstance(v, (int, float))]
                if other:
                    got[int(r["week"])] = float(other[0])
        if got:
            return got
    return {}


def read(series: list[dict[str, Any]], sector: str, named: list[str], least: float, known: dict[str, Any] | None = None) -> dict[str, Any] | None:
    """The lots in an account: {"buy", "sell": the two lines, "costs", "sales": by week, "gap": weeks from one to the other}.
    known: the lines and the gap as found in an earlier week, when more of last year was at hand."""
    if known:
        by = {k: {r["week"]: r["who"][known[k]] for r in series if (r.get("who") or {}).get(known[k])} for k in ("buy", "sell")}
        return {**known, "costs": by["buy"], "sales": by["sell"]}
    top: dict[str, float] = {}
    for r in series:
        for k, v in (r.get("who") or {}).items():
            top[k] = max(top.get(k, 0.0), v or 0.0)
    if not named or not any(g in (sector + " " + " ".join(top)).lower() for g in named):
        return None
    buys = {k: v for k, v in top.items() if k.startswith("out: ") and v >= least}
    sells = {k: v for k, v in top.items() if k.startswith("in: ") and v >= least}
    best = None
    for buy in sorted(buys, key=buys.get, reverse=True)[:2]:
        costs = {r["week"]: r["who"][buy] for r in series if (r.get("who") or {}).get(buy)}
        for sell in sorted(sells, key=sells.get, reverse=True)[:3]:
            sales = {r["week"]: r["who"][sell] for r in series if (r.get("who") or {}).get(sell)}
            for gap in range(1, 13):                        # each lot is sold so many weeks later, at about one margin
                pairs = [sales[w + gap] / c for w, c in costs.items() if w < -12 and w + gap in sales]
                due = sum(1 for w in costs if w < -12 and any(r["week"] == w + gap for r in series))
                if len(pairs) < 3 or len(pairs) < 0.8 * due:
                    continue
                spread = pstdev(pairs) / mean(pairs)
                if best is None or spread < best[0]:
                    best = (spread, {"buy": buy, "sell": sell, "costs": costs, "sales": sales, "gap": gap})
    return best[1] if best else None


def pay(lot: dict[str, Any], index: dict[int, float], week: int, advance: bool) -> bool:
    """Would a lot bought now sell for more than it costs?"""
    if advance:
        return True
    sold = [(w, lot["sales"][w + lot["gap"]] / c) for w, c in lot["costs"].items() if -12 <= w < week and w + lot["gap"] in lot["sales"]]
    if not sold:
        return False
    w, share = max(sold)                                    # the last lot sold, at this week's price
    now = index.get(week) or index.get(max(index)) if index else None
    return share * (index[w] / now if now and w in index else 1.0) >= 1.0


def advanced(lot: dict[str, Any], week: int) -> bool:
    """Has its buyer paid in the last twelve weeks with no lot behind it? Only for one that bought none lately: then that
    money is an advance on this season's lots."""
    if any(week - 12 - lot["gap"] <= w < 1 for w in lot["costs"]):
        return False
    return any(week - 12 <= w < week and w - lot["gap"] not in lot["costs"] for w in lot["sales"])


def without(series: list[dict[str, Any]], lot: dict[str, Any]) -> list[dict[str, Any]]:
    """The account without its lots and their sales."""
    out = []
    for r in series:
        who = {k: v for k, v in (r.get("who") or {}).items() if k not in (lot["buy"], lot["sell"])}
        out.append({**r, "who": who, "in": sum(v for k, v in who.items() if k.startswith("in: ")), "out": sum(v for k, v in who.items() if k.startswith("out: "))})
    return out


def still_to_sell(lot: dict[str, Any], week: int) -> dict[int, float]:
    """Money still to come from lots already bought, by week."""
    shares = [lot["sales"][w + lot["gap"]] / c for w, c in lot["costs"].items() if w + lot["gap"] in lot["sales"]]
    share = min(shares[-3:]) if shares else 1.0
    return {w + lot["gap"]: c * share for w, c in lot["costs"].items() if w < week <= w + lot["gap"]}


def size(lot: dict[str, Any], week: int) -> float:
    """What one lot costs now: the last ones bought in the half year behind us, or those of the same weeks a year ago."""
    near = [c for w, c in sorted(lot["costs"].items()) if w > week - YEAR + 26] or [c for w, c in lot["costs"].items() if w < week - YEAR + 26]
    return max(near[-4:]) if near else 0.0
