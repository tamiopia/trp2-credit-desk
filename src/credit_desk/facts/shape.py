"""Find what we need in a record by its shape, not by a guessed field name (a Week 2/3 lesson).

A borrower list is the list of objects that each carry a borrower-like id. A weekly series is the
list of objects that each carry a week number and some amounts. A field is found by a set of
word stems, and every lookup says which key it used, so runs/ shows what was matched.
"""
from __future__ import annotations

import re
from typing import Any, Iterable

ID_RE = re.compile(r"^[A-Za-z]{1,3}[-_]?\d{1,4}$")

STEMS = {
    "id": ["borrower_id", "borrower", "id", "code", "account"],
    "name": ["name", "business", "company", "trading_name"],
    "limit": ["limit"],
    "drawn": ["drawn", "outstanding", "owed", "balance_owed", "used", "utilised", "utilized"],
    "funds": ["funds", "available", "budget"],
    "capital": ["capital"],
    "week": ["week", "wk"],
    "weeks_over": ["weeks_over_limit", "weeks_over", "over_limit"],
    "waiting": ["suppliers_waiting", "waiting", "arrears", "overdue"],
    "security": ["security", "collateral"],
    "status": ["status", "state", "trading"],
    "inflow": ["money_in", "inflow", "credits", "credit", "receipts", "deposits", "in", "sales", "takings"],
    "outflow": ["money_out", "outflow", "debits", "debit", "payments", "withdrawals", "out", "spend"],
}


def _norm(k: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(k).lower()).strip("_")


def find_key(obj: dict, field: str, exclude: Iterable[str] = ()) -> str | None:
    """Best key in obj for a field: exact stem first, then a key that contains the stem."""
    if not isinstance(obj, dict):
        return None
    keys = [k for k in obj if k not in set(exclude)]
    for stem in STEMS.get(field, [field]):
        for k in keys:
            if _norm(k) == stem:
                return k
    for stem in STEMS.get(field, [field]):
        if len(stem) < 3:
            continue
        for k in keys:
            if stem in _norm(k):
                return k
    return None


def num(v: Any) -> float | None:
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        s = v.replace(",", "").strip()
        m = re.search(r"-?\d+(\.\d+)?", s)
        return float(m.group(0)) if m else None
    if isinstance(v, dict):
        for k in ("value", "amount", "k", "thousand"):
            if k in v:
                return num(v[k])
    return None


def get_num(obj: dict, field: str, exclude: Iterable[str] = ()) -> tuple[float | None, str | None]:
    k = find_key(obj, field, exclude)
    return (num(obj.get(k)), k) if k else (None, None)


def walk_lists(obj: Any, depth: int = 0) -> Iterable[list]:
    if depth > 5:
        return
    if isinstance(obj, list):
        yield obj
        for x in obj:
            yield from walk_lists(x, depth + 1)
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from walk_lists(v, depth + 1)


def borrower_id_of(row: dict) -> str | None:
    k = find_key(row, "id")
    if k and isinstance(row.get(k), (str, int)) and ID_RE.match(str(row[k])):
        return str(row[k])
    for v in row.values():          # an id under another name
        if isinstance(v, str) and ID_RE.match(v):
            return v
    return None


def find_borrower_rows(obj: Any) -> list[dict]:
    """The longest list of dicts whose entries each carry a borrower-like id."""
    best: list[dict] = []
    for lst in walk_lists(obj):
        rows = [x for x in lst if isinstance(x, dict) and borrower_id_of(x)]
        if len(rows) >= max(2, len(lst) // 2) and len(rows) > len(best):
            best = rows
    if not best and isinstance(obj, dict):   # a dict keyed by borrower id
        rows = [{"id": k, **v} for k, v in obj.items() if isinstance(v, dict) and ID_RE.match(str(k))]
        best = rows
    return best


def find_series(obj: Any) -> list[dict]:
    """The longest list of dicts that each carry a week and at least one amount."""
    best: list[dict] = []
    for lst in walk_lists(obj):
        rows = [x for x in lst if isinstance(x, dict) and find_key(x, "week") and
                sum(1 for v in x.values() if num(v) is not None) >= 2]
        if len(rows) > len(best):
            best = rows
    return best


def first_number_near(text: str, word: str) -> float | None:
    """A number written after a word in a page, e.g. 'capital (60,000)'."""
    m = re.search(word + r"[^0-9]{0,40}([0-9][0-9,]*(\.[0-9]+)?)", text or "", re.I)
    return num(m.group(1)) if m else None


def to_text(obj: Any) -> str:
    if isinstance(obj, str):
        return obj
    if isinstance(obj, dict):
        for k in ("text", "content", "body", "markdown", "page"):
            if isinstance(obj.get(k), str) and len(obj[k]) > 40:
                return obj[k]
    import json

    return json.dumps(obj, ensure_ascii=False)
