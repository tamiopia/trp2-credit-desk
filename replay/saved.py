"""Replay of finished runs: the desk's code works a saved quarter again, under the handbook's rules.

  python -m replay.saved [--label before] [--check]

What each borrower needed (drawn plus suppliers waiting) is taken week by week from the saved desk pages, and so
are its statement, file, the officer's report and the judge's answers. The limits are the code's own. So two
versions of the code can be compared on the same quarters; it costs nothing and sends nothing.
--check sends the limits the run really sent instead, to see how near the replay comes to what happened.

What a borrower would have needed after the week it stopped was never seen, so each run is played twice:
  grows   it goes on as in its last four weeks, the pace halving every FADE_WEEKS
  paid    the same, but one whose officer saw approved papers is paid in week PAID_WEEK, as happened to those that lived
Not modelled: a good customer that leaves, and sales a stopped customer's supplier makes elsewhere.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import median
from typing import Any

from credit_desk.facts import shape
from credit_desk.facts.reader import parse_desk
from credit_desk.facts.statement import weekly
from credit_desk.llm import LLMResult
from credit_desk.lots import prices
from credit_desk.risk import stopped
from credit_desk.settings import load_policy
from credit_desk.signs import round_trip, walk_ins_fall

from .scenarios import ROOT, WEEKS, RuleDesk, play

PAID_WEEK = 8
FADE_WEEKS = 4          # as in the desk's own forecast: no borrower seen to the end went on at one pace for months
PAPERS = re.compile(r"approved|bank slip", re.I)        # what the officer saw that money is really on its way
PASSED_ON = 0.7         # of what a borrower makes its suppliers wait for, the part owed to its supplier on this book (statements)
LOTS = re.compile(r"([\w ]+?) (?:is|are) bought in whole lots", re.I)


def load(p: Path) -> Any:
    """A saved answer, without the envelope the first runs kept around it."""
    d = json.loads(p.read_text(encoding="utf-8"))
    return d["data"]["response"] if isinstance(d, dict) and isinstance(d.get("data"), dict) and "response" in d["data"] else d


class SavedJudge:
    """The run's own answers, week by week. A borrower that had stopped then and trades now gets its last ones."""

    def __init__(self, run: Path):
        self.said: dict[str, dict[int, dict]] = {}
        for f in sorted(run.glob("week-*/judge.json")):
            week = int(f.parent.name[-2:])
            limits = {b.borrower_id: b.limit for b in parse_desk(load(f.parent / "raw" / "desk.json")).borrowers}
            for j in load(f):
                if j.get("source") != "fallback":
                    self.said.setdefault(j["subject_id"], {})[week] = {**j, "was": limits.get(j["subject_id"])}

    def complete_json(self, model: str, system: str, user: dict, schema: dict, name: str = "answer") -> LLMResult:
        if name != "judgment":
            return LLMResult(data={"fields": {}, "record_ids": []}, model=model, tokens_in=0, tokens_out=0, cost_usd=0.0)
        said, limit = self.said.get(user["borrower_id"], {}), user["desk_row"]["limit"] or 0.0
        past = [w for w in said if w <= user["week"]]
        j = said[max(past) if past else min(said)] if said else {}
        ratio = (j.get("proposed_limit") or 0) / j["was"] if j.get("was") and j.get("proposed_limit") is not None else 1.0
        seen = str((user.get("officer_visit") or {}).get("seen") or "")
        data = {"decision": j.get("decision", "hold"), "proposed_limit": round(limit * ratio), "can_repay": j.get("can_repay", "unsure"),
                "outlook_pct": j.get("outlook_pct", 15), "visit_value": j.get("visit_value", 0.2), "rationale": "as the run's judge said",
                "money_coming": "yes" if PAPERS.search(seen) else "unsure",
                "cited_record_ids": user["record_ids_you_may_cite"], "confidence": 0.8}
        return LLMResult(data=data, model=model, tokens_in=0, tokens_out=0, cost_usd=0.0)


class SavedDesk(RuleDesk):
    gain, lead, fall, fall_weeks = 0.10, 2, 0.25, 5
    wait = 0.12             # what suppliers really waited for at most in every saved run, as a share of the opening limit

    def __init__(self, run: Path, paid: bool):
        folders = {int(p.name[-2:]): p for p in sorted(run.glob("week-*")) if parse_desk(load(p / "raw" / "desk.json")).borrowers}
        pages = {w: parse_desk(load(p / "raw" / "desk.json")) for w, p in folders.items()}
        w0, w1 = min(pages), max(pages)
        first = pages[w0]
        end = load(run / "valuation.json")["desk"] if (run / "valuation.json").exists() else None
        end = parse_desk(end) if end else None
        recs, told = load(folders[w1] / "raw" / "records.json"), load(folders[w1] / "raw" / "pages.json")
        texts = {k: shape.to_text(v) for k, v in told.items()}
        m = LOTS.search(texts.get("handbook", ""))
        goods = [g.split()[-1].lower() for g in re.split(r" and |,", m.group(1))] if m else []
        self.seen, self.sent, self.names = {}, {}, {b.borrower_id: b.name for b in first.borrowers}
        for f in run.glob("week-*/scheduler.json"):
            for a in load(f):
                if a["action"] == "send_officer" and a.get("sent"):
                    self.seen[a["subject_id"]] = a["result"]
                elif a["action"] in ("set_limit", "ask_security") and a.get("sent"):
                    self.sent.setdefault(int(f.parent.name[-2:]), []).append((a["action"], a["subject_id"], a.get("amount")))
        book: dict[str, dict] = {}
        for b in first.borrowers:
            i = b.borrower_id
            need, over = {}, None
            for w, d in pages.items():
                r = d.row(i)
                if stopped(r) and over is None:
                    over = w
                if over is None or w == over:
                    need[w] = (r.drawn or 0) + (r.waiting or 0)
            for w in range(0, w0):
                need[w] = need[w0]
            last = max(need)
            pace = (need[last] - need[max(0, last - 4)]) / 4
            e = end.row(i) if end else None
            if over is None and e is not None:                          # seen again at the valuation
                for w in range(last + 1, 28):
                    need[w] = need[last] + ((e.drawn or 0) + (e.waiting or 0) - need[last]) * (w - last) / (27 - last)
            else:
                for w in range(last + 1, 28):
                    need[w] = max(0.0, need[w - 1] + pace * 0.5 ** ((w - last - 1) // FADE_WEEKS))
                if paid and re.search("approved", str(self.seen.get(i)), re.I) and last <= PAID_WEEK:
                    drop = need[PAID_WEEK] - need[w0]
                    need.update({w: need[w0] for w in range(PAID_WEEK + 1, 28) if drop > 0})
            file = recs[i]["file"] if isinstance(recs[i].get("file"), dict) else {}
            file = ((file.get("data") or {}).get("response") or file)
            lines = {r["week"]: r for r in weekly(recs[i].get("statement"))[0]}
            book[i] = dict(limit=b.limit, opening=b.limit, need=need[0], need_of=need, change=None, choice=False, worth=float(file.get("valued_last_year") or 0),
                           lots={}, leaves=None, file=file, lines=lines, last=last, yearly=False, sales=0.25, supplier="", stopped=None, drawn=min(need[0], b.limit),
                           waiting=0.0, over=0, status="trading", security=None, skipped=0, bought=0, hist=[], note="", real=False, sales_due={}, was_wait={w: pages[w].row(i).waiting or 0 for w in pages}, stop_seen=over)
        super().__init__(book, first.funds)
        self.cap = first.borrower_cap or self.cap
        self.pages = texts
        self.market = told.get("market")
        for i, x in book.items():
            if not x["lines"]:
                continue
            x["real"] = min(x["lines"]) < 1                             # its statement was read in full
            if x["real"]:
                x["hist"] = []
            if any(g in (x["file"].get("sector", "") + str([k for r in x["lines"].values() for k in r.get("who") or {}])).lower() for g in goods):
                self._find_lots(x, w1, prices(told.get("market")))
            # a supplier on this book: what its customers on the book paid it
            x["customers"] = {c: median(r["who"][f"in: {n}"] for r in x["lines"].values() if f"in: {n}" in (r.get("who") or {}))
                              for c, n in self.names.items() if c != i and any(f"in: {n}" in (r.get("who") or {}) for r in x["lines"].values())}
        cfg = load_policy()["signs"]
        for i, x in book.items():                                       # the valuers find it can't repay, trading or not
            lines = [x["lines"][w] for w in sorted(x["lines"])]
            x["lost"] = bool(x["stop_seen"] is not None and x["file"].get("asks_for") and not PAPERS.search(str(self.seen.get(i)))
                             or any(f(([r for r in lines if r["week"] < w]), w, cfg) for f in (round_trip, walk_ins_fall) for w in range(1, w1 + 1)))
        for x in book.values():                                         # past what was seen: its own pace, and its customers as they were then
            if x.get("customers"):
                hit = lambda w: sum(p * self._unsold(book[c]["stop_seen"], w) + PASSED_ON * self._wait_then(book[c], w) for c, p in x["customers"].items())  # noqa: E731,B023
                own = [x["need_of"][w + 1] - x["need_of"][w] - hit(w) for w in range(1, x["last"])]
                for w in range(x["last"], 27):
                    x["need_of"][w + 1] = max(0.0, x["need_of"][w] + sum(own) / max(1, len(own)) + hit(w))
        self.funds0 = {w: d.funds for w, d in pages.items()}

    @staticmethod
    def _find_lots(x: dict, until: int, index: dict) -> None:
        tot: dict[str, float] = {}
        for w, r in x["lines"].items():
            for k, v in (r.get("who") or {}).items():
                tot[k] = max(tot.get(k, 0), v)
        out = max((k for k in tot if k.startswith("out")), key=tot.get)
        if tot[out] < x["opening"] * 0.1:                               # wages, not a lot
            return
        inn = max((k for k in tot if k.startswith("in")), key=tot.get)
        x["buy_line"], x["sell_line"] = out, inn
        buys = {w: r["who"][out] for w, r in x["lines"].items() if w > -6 and out in (r.get("who") or {})}
        sells = {w: r["who"][inn] for w, r in x["lines"].items() if w > 0 and inn in (r.get("who") or {})}
        during = [w for w in buys if w > 0]
        if len([w for w in buys if w <= 0]) >= 3:                       # buys every week: each lot is sold some weeks later
            gap = next((g for g in range(1, 9) for m in [[w for w in range(1, until) if w not in buys]] if m and all((w + g not in sells) for w in m if w + g < until) and any(w + g < until for w in m)), 4)
            cost, sale = sum(buys.values()) / len(buys), sum(sells.values()) / max(1, len(sells))
            for w in range(1, until):
                x["lots"][w] = (buys.get(w, cost), w in buys, w + gap, sells.get(w + gap, sale))
            cost, sale = buys[max(buys)], sells[max(sells)] if sells else sale
            line = lambda k, w: (x["lines"].get(w, {}).get("who") or {}).get(k)  # noqa: E731
            known = [(w, line(inn, w + gap) / line(out, w)) for w in range(-4, until) if line(out, w) and line(inn, w + gap)]
            if known and index:                                         # what a lot sells for over its cost follows the price it was bought at
                w_, r_ = known[0]
                at = lambda w: index.get(w) or index[max(index)]        # noqa: E731
                for w in range(1, until):
                    c, was, due, s = x["lots"][w]
                    x["lots"][w] = (c, was, due, s if was and due in sells else c * r_ * at(w_) / at(w))
                sale = cost * r_ * at(w_) / at(until)
            for w in range(until, 27):                                  # it goes on buying after the quarter, if its lots still fit
                x["lots"][w] = (cost, True, w + gap, sells.get(w + gap, sale))
        else:                                                           # a season: the lots are sold in the order they were bought
            for w, s in zip(sorted(during), [*sorted(sells), *[None] * len(during)]):
                x["lots"][w] = (buys[w], True, s, sells.get(s, 0.0))
            old_buys = {w: r["who"][out] for w, r in x["lines"].items() if w < -12 and out in (r.get("who") or {})}
            old_sells = {w: r["who"][inn] for w, r in x["lines"].items() if w < -12 and inn in (r.get("who") or {})}
            paid = any(inn in (x["lines"].get(w, {}).get("who") or {}) for w in range(-4, 2))
            gap = next((g for g in range(4, 13) if old_buys and all(w + g in old_sells for w in old_buys)), None)
            if paid and gap:                                            # an advance was paid: last year's lots it didn't buy this time were skipped
                for w, c in old_buys.items():
                    if 1 <= w + 52 <= until and w + 52 not in x["lots"]:
                        x["lots"][w + 52] = (c, False, w + 52 + gap, old_sells[w + gap])

    @staticmethod
    def _unsold(stop: int | None, week: int) -> float:
        """The part of what a stopped customer bought that its supplier can't sell: all of it for three weeks, then
        almost half until two months have passed (closed file 4, and the suppliers' own statements)."""
        since = -1 if stop is None else week - stop
        return 1.0 if 0 <= since < 3 else 0.46 if 3 <= since < 9 else 0.0

    @staticmethod
    def _wait_then(c: dict, week: int) -> float:
        """What customer c made its suppliers wait for more this week, in the run itself."""
        return c["was_wait"].get(week, 0) - c["was_wait"].get(week - 1, 0) if week > 1 and (c["stop_seen"] is None or week <= c["stop_seen"]) else 0.0

    def advance(self) -> None:
        w = self.week
        before = {i: x["waiting"] for i, x in self.b.items()}
        for i, x in self.b.items():
            if x["status"] != "trading":
                continue
            d = x["need_of"].get(w + 1, x["need"]) - x["need_of"].get(w, x["need"]) if w < 27 else 0.0
            lot = x["lots"].get(w)
            d += x["sales_due"].pop(w, 0.0)
            if lot:
                cost, was_bought, due, sale = lot
                own = d - (cost if was_bought else 0.0)
                fits = x["need"] + own + cost <= x["limit"] + 0.5
                if fits or sale >= cost:                                # skipping one that sells for less than it cost is no loss
                    x["bought" if fits else "skipped"] += 1
                if fits != was_bought:                                  # bought now and not then, or the other way round
                    d += cost if fits else -cost
                    adj = x.setdefault("adj", {})
                    adj.setdefault(w, {})[x["buy_line"]] = cost if fits else -cost
                    if due:
                        adj.setdefault(due, {})[x["sell_line"]] = sale if fits else -sale
                        x["sales_due"][due] = x["sales_due"].get(due, 0.0) + (-sale if fits else sale)
            for c, pays in (x.get("customers") or {}).items():          # its customers on this book: then against now
                now = self.b[c]
                d += pays * (self._unsold(now["stopped"], w) - self._unsold(now["stop_seen"], w))
                d += PASSED_ON * ((before[c] - now.get("wait_before", 0.0)) - self._wait_then(now, w)) if w > 1 else 0.0
            if self.hurt(x, w):
                d += x["opening"] * x["sales"] * self.fall * 2 / 3
            x["need"] = max(0.0, x["need"] + d)
            x["waiting"] = min(max(0.0, x["need"] - x["limit"]), x["opening"] * self.wait)
            x["drawn"] = x["need"] - x["waiting"]
            x["over"] = x["over"] + 1 if x["drawn"] > x["limit"] + 0.5 else 0
            self.interest += x["drawn"] * 0.0035
            r = x["lines"].get(w)
            if x["real"]:
                x["hist"].append({"week": w, "rows": r, "net": d, "drawn": x["drawn"]})
            else:
                self._line(x, w, x["drawn"], d)
            if x["over"] >= self.weeks_over:
                x.update(status="stopped trading", stopped=w)
        for i, x in self.b.items():
            x["wait_before"] = before[i]
        self.week += 1

    def in_use(self) -> float:
        return sum((x["drawn"] if self.week - x["stopped"] <= 12 else 0.0) if x["stopped"] is not None else max(x["limit"], x["drawn"]) for x in self.b.values())

    def _t_read_desk(self) -> dict:
        d = super()._t_read_desk()
        for r in d["borrowers"]:
            f = self.b[r["id"]]["file"]
            r.update(name=self.names[r["id"]], sector=f.get("sector", ""), group=f.get("group", ""))
        return d

    def _t_read_file(self, borrower: str) -> dict:
        return self.b[borrower]["file"]

    def _t_read_statement(self, borrower: str, from_week: int, to_week: int) -> dict:
        x = self.b[borrower]
        if not x["real"]:                                               # that run couldn't read statements: made up from the need
            return super()._t_read_statement(borrower, from_week, to_week)
        if not 1 <= to_week - from_week + 1 <= self.span:
            raise AssertionError("span")
        rows, done = [], {h["week"]: h for h in x["hist"]}
        top = to_week if from_week >= 1 or to_week < 1 else 0           # weeks from 1 on are read on their own
        for w in range(from_week, top + 1):
            if w >= max(1, self.week):
                continue
            r = x["lines"].get(w)
            who = dict((r or {}).get("who") or {})
            if w in done and w >= 1:                                    # other sales or purchases than then: one line that says so
                gap = done[w]["net"] - ((r["out"] or 0) - (r["in"] or 0) if r else 0.0)
                for k, v in (x.get("adj") or {}).get(w, {}).items():     # lots bought now and not then, on their own lines
                    who[k] = who.get(k, 0) + v
                    gap -= v if k.startswith("out") else -v
                who = {k: v for k, v in who.items() if v > 1}
                key = "out: Other inputs" if gap > 0 else "in: Counter sales"
                if abs(gap) > 50:
                    who[key] = who.get(key, 0) + abs(gap)
            rows += [f"{w}|{k.split(': ', 1)[0]}|{k.split(': ', 1)[1]}|{round(v)}" for k, v in who.items()]
        return {"rows": rows}

    def _t_read_page(self, page: str) -> dict:
        if page == "market" and isinstance(self.market, dict) and isinstance(self.market.get("prices"), list):   # as far ahead as the run showed it
            return {**self.market, "prices": [r for r in self.market["prices"] if r["week"] <= self.week + 5]}
        return {"text": self.pages.get(page, "")}

    def _t_send_officer(self, borrower: str) -> dict:
        super()._t_send_officer(borrower)
        return self.seen.get(borrower) or {"seen": "Nothing new to report."}


def one(run: Path, paid: bool, check: bool) -> dict:
    d = SavedDesk(run, paid)
    if check:
        for w in range(1, WEEKS + 1):
            d.advance()
            d.funds = d.funds0.get(w, d.funds)
            for act, b, amount in d.sent.get(w, []):
                x = d.b[b]
                if act == "set_limit":
                    x["limit"] = float(amount)
        weeks = []
    else:
        weeks = play(d, SavedJudge(run), Path(tempfile.mkdtemp()), run.name[:8])
    quarter_stops = {i: x["stopped"] for i, x in d.b.items() if x["stopped"] is not None}
    limits = {i: round(x["limit"]) for i, x in d.b.items()}
    v = d.value()
    return {"run": run.name[:8], "future": "paid" if paid else "grows", "book": v["book"], "stopped": {i: x["stopped"] for i, x in d.b.items() if x["stopped"] is not None},
            "in_quarter": quarter_stops, "skipped": sum(x["skipped"] for x in d.b.values()), "bought": sum(x["bought"] for x in d.b.values()),
            "lost": round(sum(x["drawn"] for x in d.b.values() if x["stopped"] is not None)),
            "refused": len(d.refused), "errors": sum("0 errors" not in w["summary"] for w in weeks), "limits": limits,
            "moves": [[w["week"], a.action, a.subject_id, a.amount] for w in weeks for a in w["sent"] if a.action != "file_outlook"]}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", default="latest")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--runs", nargs="+", help="starts of run ids; all saved runs when left out")
    a = ap.parse_args(argv)
    folders = [p for p in sorted((ROOT / "runs").iterdir()) if p.is_dir() and list(p.glob("week-*/raw/desk.json"))
               and (not a.runs or any(p.name.startswith(r) for r in a.runs))]
    with ProcessPoolExecutor(4) as pool:
        rows = list(pool.map(one, *zip(*[(p, paid, a.check) for p in folders for paid in (False, True)])))
    for r in rows:
        print(f"{r['run']} {r['future']:5} book {r['book']:>7}  lost {r['lost']:>6}  skipped {r['skipped']:>2}  refused {r['refused']}  errors {r['errors']}  stopped {r['stopped']}")
    print("sum of books", sum(r["book"] for r in rows))
    (ROOT / "runs" / f"saved-{a.label}.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
