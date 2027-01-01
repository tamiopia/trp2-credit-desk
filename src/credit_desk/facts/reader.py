"""Reader: each week, read what the bank knows. Raw answers are kept whole in the run folder.

Pages (handbook, closed files, market) are read once per run and the market page every week.
Files and statements are read for every borrower every week, a few at once: a week lasts two minutes
and one record can take several seconds.
"""
from __future__ import annotations

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from ..schemas import BorrowerRow, DeskSnapshot
from ..rules import shorter
from . import shape

PAGES = ("handbook", "closed-files", "market")


def parse_desk(raw: Any) -> DeskSnapshot:
    obj = raw if isinstance(raw, dict) else {}
    week, _ = shape.get_num(obj, "week")
    funds, _ = shape.get_num(obj, "funds")
    capital, _ = shape.get_num(obj, "capital")
    cap = next((shape.num(v) for k, v in obj.items() if not isinstance(v, (dict, list)) and "limit" in k.lower()
                and ("borrower" in k.lower() or "group" in k.lower())), None)
    rows = []
    for r in shape.find_borrower_rows(raw):
        bid = shape.borrower_id_of(r) or ""
        over, ok = shape.get_num(r, "weeks_over")       # before the limit: its name may hold the word too
        limit, lk = shape.get_num(r, "limit", exclude=[ok] if ok else [])
        drawn, _ = shape.get_num(r, "drawn", exclude=[lk] if lk else [])
        waiting, _ = shape.get_num(r, "waiting")
        sec_k = shape.find_key(r, "security")
        name_k = shape.find_key(r, "name", exclude=[shape.find_key(r, "id") or ""])
        st_k = shape.find_key(r, "status")
        rows.append(BorrowerRow(borrower_id=bid, name=str(r.get(name_k, "")) if name_k else "",
                                limit=limit, drawn=drawn, status=str(r.get(st_k, "")) if st_k else "",
                                weeks_over=int(over or 0), waiting=waiting or 0.0, security=str(r.get(sec_k) or "") if sec_k else "",
                                extra={k: v for k, v in r.items() if not isinstance(v, (dict, list))}))
    return DeskSnapshot(week=int(week) if week is not None else None, funds=funds, capital=capital,
                        borrower_cap=cap, borrowers=rows, record_id=f"desk:w{int(week) if week is not None else 0}", raw=raw)


def read_week(tools: Any, runlog: Any, week_hint: int | None, have_pages: dict[str, Any] | None,
              tries: int = 6, wait_s: float = 5.0, weeks_back: int = 8, parallel: int = 1,
              on_shorter: Any = None) -> dict[str, Any]:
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
    refused: list[tuple[str, str]] = []
    allowed = {"weeks": weeks_back}

    def span(weeks: int) -> dict[str, int]:         # a week's line is whole only after it closes
        return {"from_week": week - weeks, "to_week": week - 1}

    def read(job: tuple[str, dict]) -> Any:
        try:
            if job[0] != "read_statement":
                return tools.call(job[0], **job[1])
            weeks = allowed["weeks"]
            try:
                return tools.call(job[0], **job[1], **span(weeks))
            except Exception as e:  # refused as too long: ask once for what the refusal allows, else for half
                fewer = shorter(weeks, f"{getattr(e, 'code', None) or ''} {e}")
                if fewer is None:
                    raise
                got = tools.call(job[0], **job[1], **span(fewer))
                allowed["weeks"] = min(allowed["weeks"], fewer)
                return got
        except Exception as e:      # a record that won't read is noted, the week goes on
            refused.append((job[0], str(getattr(e, "code", None) or e)[:80]))
            return {"error": str(e)}

    def failed(page: Any) -> bool:  # the run's good answers carry "error": null
        return page is None or (isinstance(page, dict) and bool(page.get("error")))

    want = [p for p in PAGES if p == "market" or failed(pages.get(p))]
    bids = [b.borrower_id for b in desk.borrowers]
    jobs = [("read_page", {"page": p}) for p in want]
    for bid in bids:
        jobs += [("read_file", {"borrower": bid}), ("read_statement", {"borrower": bid})]
    with ThreadPoolExecutor(max_workers=max(1, parallel)) as pool:
        got = list(pool.map(read, jobs))
    for p, page in zip(want, got):
        if not failed(page) or p not in pages:
            pages[p] = page
    rest = got[len(want):]
    records = {bid: {"file": rest[2 * i], "statement": rest[2 * i + 1]} for i, bid in enumerate(bids)}
    if desk.capital is None:
        cap = shape.first_number_near(shape.to_text(pages.get("handbook")), "capital")
        if cap:
            desk.capital = cap
    if runlog:
        runlog.write_week(week, "raw/desk.json", desk_raw)
        runlog.write_week(week, "raw/pages.json", pages)
        runlog.write_week(week, "raw/records.json", records)
    if allowed["weeks"] < weeks_back and on_shorter:
        on_shorter(allowed["weeks"])
    counts = Counter(refused)
    asked = Counter(j[0] for j in jobs)
    problems = [f"{tool} failed {n} of {asked[tool]}: {why}" for (tool, why), n in sorted(counts.items())]
    return {"desk": desk, "week": week, "pages": pages, "records": records, "problems": problems}
