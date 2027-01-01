"""Reader: each week, read what the bank knows. Raw answers are kept whole in the run folder.

Pages (handbook, closed files, market) are read once per run and the market page every week.
Files and statements are read for every borrower every week.
"""
from __future__ import annotations

from typing import Any

from ..schemas import BorrowerRow, DeskSnapshot
from . import shape

PAGES = ("handbook", "closed-files", "market")


def parse_desk(raw: Any) -> DeskSnapshot:
    obj = raw if isinstance(raw, dict) else {}
    week, _ = shape.get_num(obj, "week")
    funds, _ = shape.get_num(obj, "funds")
    capital, _ = shape.get_num(obj, "capital")
    rows = []
    for r in shape.find_borrower_rows(raw):
        bid = shape.borrower_id_of(r) or ""
        limit, lk = shape.get_num(r, "limit")
        drawn, _ = shape.get_num(r, "drawn", exclude=[lk] if lk else [])
        name_k = shape.find_key(r, "name", exclude=[shape.find_key(r, "id") or ""])
        st_k = shape.find_key(r, "status")
        rows.append(BorrowerRow(borrower_id=bid, name=str(r.get(name_k, "")) if name_k else "",
                                limit=limit, drawn=drawn, status=str(r.get(st_k, "")) if st_k else "",
                                extra={k: v for k, v in r.items() if not isinstance(v, (dict, list))}))
    return DeskSnapshot(week=int(week) if week is not None else None, funds=funds, capital=capital,
                        borrowers=rows, record_id=f"desk:w{int(week) if week is not None else 0}", raw=raw)


def read_week(tools: Any, runlog: Any, week_hint: int | None, have_pages: dict[str, Any] | None,
              tries: int = 6, wait_s: float = 5.0, weeks_back: int = 12) -> dict[str, Any]:
    import time

    for i in range(tries):            # the books are ready a few virtual minutes after the desk opens
        desk_raw = tools.call("read_desk")
        desk = parse_desk(desk_raw)
        if desk.borrowers:
            break
        if runlog:
            runlog.step("desk_not_ready", attempt=i + 1, raw=desk_raw)
        time.sleep(wait_s)
    week = desk.week if desk.week is not None else (week_hint or 0)
    pages = dict(have_pages or {})
    for p in PAGES:
        if p not in pages or p == "market":
            try:
                pages[p] = tools.call("read_page", page=p)
            except Exception as e:  # a page that won't read is noted, the week goes on
                pages.setdefault(p, {"error": str(e)})
    if desk.capital is None:
        cap = shape.first_number_near(shape.to_text(pages.get("handbook")), "capital")
        if cap:
            desk.capital = cap
    # the last closed week is the one before this: a week's line is whole only after it closes
    span = {"from_week": week - weeks_back, "to_week": week - 1}
    records: dict[str, dict[str, Any]] = {}
    for b in desk.borrowers:
        rec: dict[str, Any] = {}
        for kind in ("read_file", "read_statement"):
            try:
                rec[kind.replace("read_", "")] = tools.call(kind, borrower=b.borrower_id, **(span if kind == "read_statement" else {}))
            except Exception as e:
                rec[kind.replace("read_", "")] = {"error": str(e)}
        records[b.borrower_id] = rec
    if runlog:
        runlog.write_week(week, "raw/desk.json", desk_raw)
        runlog.write_week(week, "raw/pages.json", pages)
        runlog.write_week(week, "raw/records.json", records)
    return {"desk": desk, "week": week, "pages": pages, "records": records}
