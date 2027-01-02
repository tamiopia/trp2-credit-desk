"""Reader: each week, read what the bank knows. Raw answers are kept whole in the run folder.

Pages (handbook, closed files, market) are read every week, since the rules may change during a run. When
the handbook or the closed files can't be read, the last good copy is kept.
Files are read for every borrower every week, a few at once: a week lasts two minutes and one record
can take several seconds. A closed week's account lines don't change, so they are kept and only the
weeks not seen yet are asked for. Weeks an answer leaves out are asked for once more on their own, and
an answer with rows we can't read, or with no rows at all, is a failed read.
"""
from __future__ import annotations

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from ..schemas import BorrowerRow, DeskSnapshot
from ..risk import closed
from ..rules import shorter
from ..tools.mcp import Unauthorized
from . import shape, statement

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


def lines_of(account: dict[int, dict]) -> list[dict]:
    return [account[w] for w in sorted(account) if not account[w].get("empty")]


def read_statement(tools: Any, bid: str, have: dict[int, dict], week: int, back: int | list[int], allowed: dict[str, int],
                   alone_from: int | None) -> tuple[dict[int, dict], list[Any], list[str]]:
    """(the account by week, the answers as they came, what went wrong). A week's line is whole only after it closes."""
    account, answers, wrong, shorter_ok, refused_for_good = dict(have), [], [], [True], [False]

    def ask(a: int, b: int) -> bool:
        """One span, in shorter pieces when the tool takes fewer weeks. False when it gave nothing.
        After a refusal nothing more is asked about this borrower this week."""
        if refused_for_good[0]:
            return False
        most = allowed["weeks"]
        if b - a + 1 > most:
            return any([ask(x, y) for x, y in statement.spans(list(range(a, b + 1)), most, alone_from)])
        try:
            raw = tools.call("read_statement", borrower=bid, from_week=a, to_week=b)
        except Exception as e:
            fewer = shorter(b - a + 1, f"{getattr(e, 'code', None) or ''} {e}")
            if fewer is not None and shorter_ok[0]:     # refused as too long: once more with what the refusal allows, else half
                shorter_ok[0] = False
                allowed["weeks"] = min(allowed["weeks"], fewer)
                return ask(a, b)
            wrong.append(str(getattr(e, "code", None) or e)[:80])
            refused_for_good[0] = True
            return False
        answers.append(raw)
        lines, bad = statement.weekly(raw, (a, b))
        if bad:
            wrong.append("rows that can't be read")
        account.update({r["week"]: r for r in lines if a <= r["week"] <= b})
        if not lines and not bad and b < week - 1:          # before the account began: kept as empty, not asked for again
            account.update({w: {"week": w, "empty": True} for w in range(a, b + 1)})
        return bool(lines)

    want = [w for w in (range(week - back, week) if isinstance(back, int) else back) if w not in account]
    for a, b in statement.spans(want, allowed["weeks"], alone_from):
        if not ask(a, b):
            continue
        left = [w for w in range(a, b + 1) if w not in account]
        if left and len(left) < b - a + 1:              # part of the span came: the rest may have to be asked alone
            for x, y in statement.spans(left, allowed["weeks"], alone_from):
                ask(x, y)
    if not wrong and all(r.get("empty") for r in account.values()):
        wrong.append("no account rows")
    return account, answers, wrong


def read_week(tools: Any, runlog: Any, week_hint: int | None, have_pages: dict[str, Any] | None,
              ready_for_s: float = 30.0, wait_s: float = 5.0, weeks_back: Any = 8, parallel: int = 1,
              on_shorter: Any = None, accounts: dict[str, dict[int, dict]] | None = None,
              alone_from: int | None = None, span: int = 8, reopen: Any = None) -> dict[str, Any]:
    import time

    give_up, tries = time.time() + ready_for_s, 0
    while True:                       # the books are ready a while after the desk opens; until then it refuses, or shows nobody
        tries += 1
        refusal = None
        try:
            desk_raw = tools.call("read_desk")
            desk = parse_desk(desk_raw)
            if desk.borrowers:
                break
        except Unauthorized:          # the run is over: never again
            raise
        except Exception as e:
            refusal = e
        if runlog:
            runlog.step("desk_not_ready", attempt=tries, **({"error": str(refusal)} if refusal else {"raw": desk_raw}))
        if time.time() + wait_s > give_up:
            if refusal:
                raise refusal
            break
        time.sleep(wait_s)
        if refusal and reopen:        # in case the opening call itself was lost; it opens nothing twice
            reopen()
    week = desk.week if desk.week is not None else (week_hint or 0)
    pages = dict(have_pages or {})
    refused: list[tuple[str, str]] = []
    allowed = {"weeks": span}
    accounts = accounts if accounts is not None else {}

    def read(job: tuple[str, dict]) -> Any:
        try:
            if job[0] != "read_statement":
                return tools.call(job[0], **job[1])
            bid = job[1]["borrower"]
            account, answers, wrong = read_statement(tools, bid, accounts.get(bid, {}), week, weeks_back(week, len(bids)) if callable(weeks_back) else weeks_back, allowed, alone_from)
            accounts[bid] = account
            refused.extend(("read_statement", w) for w in dict.fromkeys(wrong))
            return {"weeks": lines_of(account), "answers": answers, **({"error": wrong[0]} if wrong and not lines_of(account) else {})}
        except Exception as e:      # a record that won't read is noted, the week goes on
            refused.append((job[0], str(getattr(e, "code", None) or e)[:80]))
            return {"error": str(e)}

    def failed(page: Any) -> bool:  # the run's good answers carry "error": null; a page with no text is no page
        return not page or (isinstance(page, dict) and (bool(page.get("error")) or page.get("text", "-") in (None, "")))

    bids = [b.borrower_id for b in desk.borrowers]
    jobs = [("read_page", {"page": p}) for p in PAGES]
    done = {b.borrower_id for b in desk.borrowers if closed(b) and accounts.get(b.borrower_id)}
    jobs += [("read_file", {"borrower": bid}) for bid in bids]
    jobs += [("read_statement", {"borrower": bid}) for bid in bids if bid not in done]     # a closed account has no new lines
    with ThreadPoolExecutor(max_workers=max(1, parallel)) as pool:
        got = list(pool.map(read, jobs))
    for p, page in zip(PAGES, got):
        if not failed(page) or p not in pages:
            if runlog and not failed(page) and not failed(pages.get(p)) and shape.to_text(page) != shape.to_text(pages[p]):
                runlog.step("page_changed", week=week, page=p)
            pages[p] = page
    byjob = {(j[0], j[1].get("borrower")): g for j, g in zip(jobs, got)}
    records = {bid: {"file": byjob[("read_file", bid)],
                     "statement": byjob.get(("read_statement", bid)) or {"weeks": lines_of(accounts[bid])}}
               for bid in bids}
    if desk.capital is None:
        cap = shape.first_number_near(shape.to_text(pages.get("handbook")), "capital")
        if cap:
            desk.capital = cap
    if runlog:
        runlog.write_week(week, "raw/desk.json", desk_raw)
        runlog.write_week(week, "raw/pages.json", pages)
        runlog.write_week(week, "raw/records.json", records)
    if allowed["weeks"] < span and on_shorter:
        on_shorter(allowed["weeks"])
    counts = Counter(refused)
    asked = Counter(j[0] for j in jobs)
    problems = [f"{tool} failed {n} of {asked[tool]}: {why}" for (tool, why), n in sorted(counts.items())]
    return {"desk": desk, "week": week, "pages": pages, "records": records, "accounts": accounts, "problems": problems}
