"""What each borrower will need to borrow in the coming weeks, worked out in code from its statement.

Need is what it owes plus what its suppliers wait for. Each coming week adds money out less money in
of the same week a year ago (its season), plus how much faster it borrows now than in its usual week of that
season, fading after a few weeks, plus interest. The usual week is the middle one, so that one large payment a
year ago isn't read as a pace. Without last year's weeks only the recent pace is carried on. It is a
plain projection: the judge still decides whether the business will live.
"""
from __future__ import annotations

from statistics import median
from typing import Any

YEAR = 52


def pace(series: list[dict[str, Any]], week: int, trend_weeks: int, apart: set[str] = frozenset()) -> float | None:
    """How much more a week it borrows now than in the same weeks a year ago, line by line in its account. Each line counts
    with its middle week, and one that shows in few weeks (a season's sales, a lump) not at all, now or a year ago: last
    year's weeks carry it. A season's purchases in three of the last four weeks are no pace that goes on.
    A line never seen before these weeks has no usual week yet: money in counts at the smaller of the last two weeks, and
    money out no more than that, so a cost that ended isn't carried on.
    Lines of the names in `apart` are left out. None when the lines or last year's weeks aren't known."""
    lines = {int(r["week"]): r["who"] for r in series if r.get("week") is not None and r.get("who")}
    now = [w for w in range(week - trend_weeks, week) if w in lines]
    then = [w - YEAR for w in range(week - trend_weeks, week + trend_weeks) if w - YEAR in lines]
    if len(now) < 2 or len(then) < 3:
        return None

    def usual(weeks: list[int], k: str) -> float:
        got = [lines[w].get(k) or 0.0 for w in weeks]
        return median(got) if sum(1 for v in got if v) > 0.6 * len(got) else 0.0

    def season(k: str) -> bool:
        return 0 < sum(1 for w in then if lines[w].get(k)) <= 0.6 * len(then)

    def more(k: str) -> float:
        if any(lines[w].get(k) for w in lines if w < week - trend_weeks):
            return usual(now, k) - usual(then, k)
        last = min(lines[w].get(k) or 0.0 for w in now[-2:])
        return min(last, usual(now, k)) if k.startswith("out") else last

    names = {k for w in now + then for k in lines[w] if k.partition(": ")[2].strip().lower() not in apart}
    return sum(more(k) * (1 if k.startswith("out") else -1) for k in names if not season(k))


def need_path(series: list[dict[str, Any]], need: float | None, week: int, ahead: int, trend_weeks: int = 4,
              interest_pct: float = 0.0, apart: set[str] = frozenset()) -> list[float]:
    """Need at the close of this week and each of the next ones, `ahead` in all. Empty when too little is known.
    The recent pace holds for trend_weeks and halves every trend_weeks after that."""
    net = {int(r["week"]): (r.get("out") or 0.0) - (r.get("in") or 0.0) for r in series
           if r.get("week") is not None and (r.get("in") is not None or r.get("out") is not None)}
    recent = [w for w in range(week - trend_weeks, week) if w in net]
    if need is None or len(recent) < 2:
        return []
    then = [net[w - YEAR] for w in range(week - trend_weeks, week + trend_weeks) if w - YEAR in net]
    faster = pace(series, week, trend_weeks, apart)
    if faster is None:
        faster = max(0.0, sum(net[w] for w in recent) / len(recent) - (median(then) if then else 0.0))
    out, now = [], float(need)
    for i in range(max(0, ahead)):
        now = now + max(now, 0.0) * interest_pct / 100.0 + net.get(week + i - YEAR, 0.0) + faster * 0.5 ** (i // max(1, trend_weeks))
        out.append(round(now, 1))
    return out


def weeks_to_read(week: int, back: int, last: int, trend_weeks: int, earliest: int | None) -> list[int]:
    """The recent closed weeks, and the weeks a year before the ones still to come."""
    want = set(range(week - back, week)) | set(range(week - trend_weeks - YEAR, last - YEAR + 1))
    return sorted(w for w in want if w < week and (earliest is None or w >= earliest))
