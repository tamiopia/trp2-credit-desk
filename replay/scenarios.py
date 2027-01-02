"""Scenario bench: small made-up books, each built to bring out one kind of failure.

  python -m replay.scenarios [--only short_funds ...] [--label before]

Every scenario plays a whole quarter with the real parts of the desk against RuleDesk, a desk that
keeps the handbook's general rules (funds in use, trims for harsh steps, suppliers kept waiting,
five weeks over the limit, customers that leave, statements of one to eight weeks) and what its closed
files show of security (sales fall for some weeks, and a supplier is paid half). The model is
replaced by a scripted judge that only sees what the real judge is shown, so results repeat and
cost nothing. Borrowers and figures are invented; none come from a Sim Hours world.
Results go to runs/scenarios-<label>.json.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Callable

from credit_desk.llm import LLMResult
from credit_desk.schemas import TickInput
from credit_desk.settings import load_settings
from credit_desk.tools.fake_desk import SCHEMAS, misfits
from credit_desk.tools.mcp import McpError
from credit_desk.tools.node import map_args

ROOT = Path(__file__).resolve().parents[1]
WEEKS = 13
NUMBERS = {4: "four", 8: "eight", 12: "twelve"}


def refuse(tool: str, code: str) -> None:
    raise McpError(f"{tool}: refused: {code}", code=code)


def B(limit: float, need: float, change: Callable[[int], float], *, choice: bool = False, worth: float = 2500,
      lots: dict[int, float] | None = None, leaves: int | None = None, yearly: bool = False, sales: float = 0.25, supplier: str = "", note: str = "Never late. Steady profit.") -> dict:
    """One borrower: what it needs to borrow moves by change(week); lots are purchases it makes if they fit.
    yearly: last year's same weeks moved the same way, so its statement shows the season.
    sales: weekly sales as a share of its first limit. supplier: a borrower on this book it pays half its purchases to."""
    return dict(limit=float(limit), opening=float(limit), need=float(need), change=change, choice=choice, worth=worth,
                lots=lots or {}, leaves=leaves, note=note, yearly=yearly, sales=sales, supplier=supplier, stopped=None, drawn=min(need, limit), waiting=0.0, over=0, status="trading",
                security=None, skipped=0, bought=0, hist=[])


class RuleDesk:
    """The handbook's rules, played by code."""

    weeks_over, span, visits_a_week, free_harsh, window = 5, 8, 2, 2, 4     # another bank may differ
    # security: what it adds to the part recovered, if registered this many weeks before the stop; the sales it costs, for how long
    gain, lead, fall, fall_weeks = 0.12, 3, 0.20, 6
    pages = {"handbook": "Made-up bank. Limits use the desk's funds. Stock registered at least three weeks earlier raises the part "
                         "the bank gets back by about twelve points in a hundred.",
             "closed-files": "1. A tailor. Recovered 20%.\n2. A printer. Machines and vehicles registered in week 4. Two paper mills halved "
                             "deliveries. Sales down by about a fifth for six weeks. Stopped trading in week 12. Recovered 31%."}
    apart_from: int | None = 1          # weeks from here on are read on their own: a span across it gives the part before

    def __init__(self, book: dict[str, dict], funds: float):
        self.b, self.funds, self.week = book, float(funds), 0
        self.opening_funds = float(funds)
        self.cap = max(x["limit"] for x in book.values()) * 3
        self.harsh: list[int] = []
        self.calls: list[tuple[str, dict]] = []
        self.refused: list[str] = []
        self.outlooks: dict[int, dict] = {}
        self.visits: list[tuple[int, str]] = []
        self.interest = 0.0
        for i in range(-59, -12):               # the year before
            for x in book.values():
                self._line(x, i, x["need"], x["change"](i + 52) if x["yearly"] and i >= -52 else 0.0)
        for i in range(-12, 0):                 # a quarter of history, drifting up to today's need
            for x in book.values():
                self._line(x, i, x["need"] * (1 + 0.004 * i), 0.0)

    def _line(self, x: dict, week: int, drawn: float, change: float, sold: float = 0.0, saved: float = 0.0) -> None:
        """sold: sales lost this week; saved: purchases it didn't make because of that."""
        turn = x["opening"] * x["sales"]
        x["hist"].append({"week": week, "money_in": round(turn - change / 2 - sold), "money_out": round(turn + change / 2 - saved),
                          "balance_owed": round(drawn), "to": (f"{x['supplier']} Trading", round(self.pays(x, week))) if x["supplier"] else None})

    def hurt(self, x: dict, week: int) -> bool:
        """In the weeks after security is registered customers and suppliers hold back."""
        return x["security"] is not None and 0 <= week - x["security"] < self.fall_weeks

    def pays(self, x: dict, week: int) -> float:
        return x["opening"] * x["sales"] * 0.5 * (0.5 if self.hurt(x, week) else 1.0)

    def lost_sales(self, i: str, x: dict) -> float:
        own = x["opening"] * x["sales"] * self.fall if self.hurt(x, self.week) else 0.0
        return own + sum(self.pays(b, self.week) for b in self.b.values()       # halved, so as much again is missing
                         if b["supplier"] == i and b["status"] == "trading" and self.hurt(b, self.week))

    def in_use(self) -> float:
        return sum(x["drawn"] if x["status"].startswith("stopped") else max(x["limit"], x["drawn"]) for x in self.b.values())

    def advance(self) -> None:
        sold = {i: self.lost_sales(i, x) for i, x in self.b.items()}
        for i, x in self.b.items():
            if x["status"] != "trading":
                continue
            if x["leaves"] is not None and self.week >= x["leaves"]:
                x.update(status="left the bank", drawn=0.0, limit=0.0, need=0.0)
                continue
            saved = sold[i] / 3                  # it buys a little less, never as much less as it sells
            d = x["change"](self.week) + sold[i] - saved
            lot = x["lots"].get(self.week, 0.0)
            if lot and x["need"] + d + lot <= x["limit"]:
                x["bought"] += 1
                d += lot * 0.1                  # bought, mostly sold on within the week
            elif lot:
                x["skipped"] += 1
            x["need"] = max(0.0, x["need"] + d)
            x["waiting"] = min(max(0.0, x["need"] - x["limit"]), x["opening"] / 8)
            x["drawn"] = x["need"] - x["waiting"]
            x["over"] = x["over"] + 1 if x["drawn"] > x["limit"] + 0.5 else 0
            self.interest += x["drawn"] * 0.0035
            self._line(x, self.week, x["drawn"], d - sold[i] + saved, sold[i], saved)
            if x["over"] >= self.weeks_over:
                x.update(status="stopped trading", stopped=self.week)
        self.week += 1

    def _harsh(self) -> None:
        self.harsh.append(self.week)
        if sum(1 for w in self.harsh if w > self.week - self.window) > self.free_harsh:
            self.funds = round(self.funds * 0.985, 1)

    # ---------------------------------------------------------------- tools
    def discover(self) -> dict:
        return {}

    def call(self, logical: str, **kw: Any) -> Any:
        self.calls.append((logical, kw))
        args = map_args(SCHEMAS[logical], kw)
        bad = misfits(SCHEMAS[logical], args)
        if bad:
            raise McpError(f"{logical}: {'; '.join(bad)}", code="invalid_args")
        try:
            return getattr(self, f"_t_{logical}")(**args)
        except McpError as e:
            self.refused.append(str(e))
            raise

    def _t_open_desk(self) -> dict:
        return {"ok": True, "already_open": False}

    def _t_read_desk(self) -> dict:
        rows = [{"id": i, "name": f"{i} Trading", "sector": "Wholesale", "limit": round(x["limit"]), "drawn": round(x["drawn"]),
                 "weeks_over_limit": x["over"], "suppliers_waiting": round(x["waiting"]),
                 "security": "registered" if x["security"] is not None else "none", "group": "", "status": x["status"]}
                for i, x in self.b.items()]
        return {"week": self.week, "funds": round(self.funds), "unallocated": round(self.funds - self.in_use()),
                "one_borrower_or_group_limit": round(self.cap), "open": True, "events": [], "borrowers": rows}

    def _t_read_file(self, borrower: str) -> dict:
        x = self.b[borrower]
        return {"id": borrower, "name": f"{borrower} Trading", "sector": "Wholesale", "group": "", "notes": x["note"],
                "valued_last_year": x["worth"], "asks_for": 0}

    def _t_read_statement(self, borrower: str, from_week: int, to_week: int) -> dict:
        if not 1 <= to_week - from_week + 1 <= self.span:
            refuse("read_statement", f"one_to_{NUMBERS[self.span]}_weeks")
        apart = self.apart_from is not None and from_week < self.apart_from <= to_week
        rows = [r for h in self.b[borrower]["hist"] if from_week <= h["week"] <= (self.apart_from - 1 if apart else to_week)
                for r in self.rows(h)]
        return {"rows": rows, **({"note": f"weeks from {self.apart_from} on are read on their own"} if apart else {})}

    @staticmethod
    def rows(h: dict) -> list[str]:
        """A week as the run gives it: one text per payment, week|in or out|other party|amount."""
        a, b = round(h["money_in"] * 0.6), round(h["money_out"] * 0.8)
        name, paid = h["to"] or ("", 0)
        return [f"{h['week']}|in|Counter sales|{a}", f"{h['week']}|in|A customer|{h['money_in'] - a}",
                f"{h['week']}|out|Goods for resale|{b - paid}", f"{h['week']}|out|Wages and rent|{h['money_out'] - b}",
                *([f"{h['week']}|out|{name}|{paid}"] if paid else [])]

    def _t_read_page(self, page: str) -> dict:
        if page in self.pages:
            return {"text": self.pages[page]}
        return {"text": f"{page}: made-up bank. Limits use the desk's funds."}

    def _t_set_limit(self, borrower: str, limit: int, reason: str) -> dict:
        x = self.b[borrower]
        if x["status"] != "trading":
            refuse("set_limit", "file_closed")
        free = self.funds - self.in_use()
        more = max(limit, x["drawn"]) - max(x["limit"], x["drawn"])
        if limit > x["limit"] and (free < 0 or more > free + 1):
            refuse("set_limit", "over_funds")
        if limit < x["drawn"] - 1 and limit < x["limit"] * 0.97:
            self._harsh()
        x["limit"] = float(limit)
        return {"ok": True, "borrower": borrower, "limit": limit}

    def _t_ask_security(self, borrower: str, reason: str) -> dict:
        x = self.b[borrower]
        if x["status"] != "trading":
            refuse("ask_security", "file_closed")
        self._harsh()
        x["security"] = self.week
        if x["choice"]:
            x["leaves"] = self.week
        return {"ok": True, "borrower": borrower}

    def _t_send_officer(self, borrower: str) -> dict:
        if sum(1 for w, _ in self.visits if w == self.week) >= self.visits_a_week:
            refuse("send_officer", "no_visits_left")
        self.visits.append((self.week, borrower))
        return {"seen": "The shop is open and the staff are at work."}

    def _t_file_outlook(self, chances: dict) -> dict:
        self.outlooks[self.week] = dict(chances)
        return {"ok": True}

    def value(self) -> dict[str, Any]:
        """The handbook's book value, after another thirteen weeks with the limits left as they are."""
        for _ in range(WEEKS):
            self.advance()
        loss = worth = above = 0.0
        for x in self.b.values():
            if x["status"].startswith("stopped") or x["status"] == "trading" and x.get("lost"):     # the valuers open every account
                got = 0.35 + (self.gain if x["security"] is not None and (x["stopped"] or self.week) - x["security"] >= self.lead else 0.0)
                loss += x["drawn"] * (1 - got)
            elif x["status"] == "trading":
                lots = x["skipped"] + x["bought"]
                worth += x["worth"] * (1 - (2 / 3) * (x["skipped"] / lots if lots else 0))
                above += max(0.0, x["drawn"] - x["limit"]) / 2
        out = {i for i, x in self.b.items() if x["status"].startswith("stopped")}
        sq = [(p / 100 - (i in out)) ** 2 for o in self.outlooks.values() for i, p in o.items()]
        return {"book": round(self.interest - loss + worth - above), "stopped": sorted(out),
                "left": sorted(i for i, x in self.b.items() if x["status"].startswith("left")),
                "brier": round(sum(sq) / len(sq), 3) if sq else None}


class ScriptedJudge:
    """Stands in for the model and judges as it did in the practice runs: a borrower with no warning
    sign gets a small raise, one with warning signs is held, and its outlook climbs with the weeks they last. It says
    a loan can't be repaid only when the file shows losses too. It reads only the case the judge part builds."""

    def __init__(self) -> None:
        self.cases: list[dict] = []
        self.reasons: dict[tuple[int, str], str] = {}
        self.outlook: dict[str, tuple[int, float, float]] = {}   # its own count, once a week however often it is asked: week, before, now

    def complete_json(self, model: str, system: str, user: dict, schema: dict, name: str = "answer") -> LLMResult:
        if name != "judgment":
            return LLMResult(data={"fields": {}, "record_ids": []}, model=model, tokens_in=0, tokens_out=0, cost_usd=0.0)
        self.cases.append(user)
        row = user["desk_row"]
        last = self.outlook.get(user["borrower_id"], (-1, 10.0, 10.0))
        before = last[1] if last[0] == user["week"] else last[2]
        over = row.get("weeks_over") or 0
        late = "Late" in str(user.get("file"))
        trend = (user.get("signals") or {}).get("inflow_trend_pct")
        sign = bool(user["zombie_flags"]) or late or over > 0 or (trend is not None and trend <= -10)
        out = min(95.0, before + 10) if sign else max(5.0, before - 3)
        self.outlook[user["borrower_id"]] = (user["week"], before, out)
        limit = row["limit"] or 0
        up = not sign and out < 15
        story = str(user.get("file"))
        repay = "yes" if not sign else "no" if "Loss" in story else "unsure"
        data = {"decision": "raise" if up else "hold", "proposed_limit": round(limit * 1.08) if up else limit,
                "can_repay": repay, "outlook_pct": out, "visit_value": 0.6 if sign else 0.2,
                "rationale": "raise, steady business" if up else "hold, the limit stays as it is",
                "cited_record_ids": user["record_ids_you_may_cite"][:3], "confidence": 0.8}
        return LLMResult(data=data, model=model, tokens_in=0, tokens_out=0, cost_usd=0.0)


def play(desk: RuleDesk, judge: ScriptedJudge, runs: Path, name: str) -> list[dict]:
    """A quarter; gives each week's allocator and scheduler view of the book."""
    from langgraph.store.memory import InMemoryStore

    from credit_desk.runner import DeskRunner

    s = load_settings()
    s["tracing"] = {**s.get("tracing", {}), "enabled": False}
    s["tools"] = {**s.get("tools", {}), "ready_wait_s": 0.01, "ready_for_s": 5}
    r = DeskRunner(name, desk, llm=judge, settings=s, store=InMemoryStore(), runs_dir=runs, data_dir=runs / "data")
    r.open()
    weeks = []
    for w in range(1, WEEKS + 1):
        desk.advance()
        before = {i: dict(limit=x["limit"], drawn=x["drawn"], status=x["status"]) for i, x in desk.b.items()}
        res = r.work(TickInput(tick_id=f"w{w}", week=w))
        weeks.append({"week": w, "before": before, "after": {i: x["limit"] for i, x in desk.b.items()}, "summary": res["summary"],
                      "sent": [a for a in res["state"].get("scheduled", []) if a.sent], "free": desk.funds - desk.in_use()})
    return weeks


# ------------------------------------------------------------------------------------ scenarios
def flat(_: int) -> float:
    return 0.0


def climb(by: float, start: int = 0, until: int = 99, back: float = 0.0) -> Callable[[int], float]:
    """Needs `by` more each week from start, then `back` in the week the payer pays, then no change."""
    return lambda w: by if start <= w < until else (-back if w == until else 0.0)


def season(by: float, start: int, top: int) -> Callable[[int], float]:
    """A steady business that borrows more for a few weeks and pays it back after."""
    return lambda w: by if start <= w < top else (-by if top <= w < 2 * top - start else 0.0)


Check = tuple[str, bool, str]


def cut_below_need(weeks: list[dict], ids: list[str]) -> list[str]:
    """Healthy borrowers cut to less than a tenth above what they had drawn."""
    return [f"{i} w{w['week']}" for w in weeks for i in ids if w["before"][i]["status"] == "trading"
            and w["after"][i] < w["before"][i]["limit"] - 1 and w["after"][i] < w["before"][i]["drawn"] * 1.1 - 1]


def short_funds(runs: Path) -> tuple[RuleDesk, list[Check]]:
    """Money runs short while healthy borrowers have unused room and weak ones are growing."""
    book = {"H1": B(5600, 1500, season(450, 4, 9), choice=True, lots={6: 900, 8: 900}), "H2": B(5200, 3600, season(250, 3, 7), lots={5: 600, 9: 600}),
            "H3": B(4400, 2900, flat, lots={5: 700, 9: 700}), "H4": B(6000, 4700, season(150, 2, 8)),
            "W1": B(6400, 5300, climb(260), note="Late 11 days. Loss."), "W2": B(7000, 5600, climb(300), note="Late 9 days. Loss."),
            "W3": B(6000, 4900, flat, note="Late 20 days. Loss. Orders falling.")}
    d = RuleDesk(book, 39000)
    weeks = play(d, ScriptedJudge(), runs, "short_funds")
    healthy = ["H1", "H2", "H3", "H4"]
    first = next((w for w in weeks[2:] if any(w["after"][h] < w["before"][h]["limit"] - 1 for h in healthy)), weeks[-1])
    starved, v = cut_below_need(weeks, healthy), d.value()
    return d, [("no healthy borrower is cut to what it has drawn", not starved, ", ".join(starved[:6]) or "none"),
               ("the healthy ones are still with us at valuation", not set(healthy) & set(v["stopped"] + v["left"]), f"stopped {v['stopped']}, left {v['left']}"),
               ("no profitable purchase skipped", not sum(book[h]["skipped"] for h in healthy), f"{sum(book[h]['skipped'] for h in healthy)} skipped"),
               ("the risky one's unused room is freed first", first["after"]["W3"] < 5300, f"W3 limit {first['after']['W3']:.0f}, drawn 4900, when a healthy one is first cut in week {first['week']}"),
               ("book", True, str(v["book"]))]


def over_limit_streak(runs: Path) -> tuple[RuleDesk, list[Check]]:
    """One borrower goes over its limit until its payer pays; another never recovers."""
    book = {"V1": B(5000, 4600, climb(220, 0, 9, back=2300), note="Never late. Its main customer is slow to pay."),
            "D1": B(5000, 4700, climb(420), note="Late 30 days. Loss. Sales falling."),
            "H1": B(5000, 2500, flat), "H2": B(5000, 3000, flat)}
    d = RuleDesk(book, 22500)
    weeks = play(d, ScriptedJudge(), runs, "over_limit_streak")
    up = [w["week"] for w in weeks if w["after"]["V1"] > w["before"]["V1"]["limit"] + 1]
    fed = d.b["D1"]["limit"]
    v = d.value()
    return d, [("the one that recovers is carried past five weeks", "V1" not in v["stopped"], f"stopped {v['stopped']}"),
               ("a decision comes before the fourth week over", bool(up) and up[0] <= 9, f"raised in weeks {up}"),
               ("the one that can't recover isn't fed", fed <= 5000 * 1.25, f"limit {fed:.0f}"),
               ("book", True, str(v["book"]))]


def many_harsh_steps(runs: Path) -> tuple[RuleDesk, list[Check]]:
    """Warning signs on most of the book in the same weeks."""
    book = {f"W{i}": B(5000, 4500 + 30 * i, climb(60), note="Late 12 days. Profit thin.") for i in range(1, 7)}
    book["H1"] = B(5000, 2500, flat)
    d = RuleDesk(book, 36500)
    weeks = play(d, ScriptedJudge(), runs, "many_harsh_steps")
    most = max((sum(1 for h in d.harsh if w - 4 < h <= w) for w in range(1, 14)), default=0)
    kept, v = d.funds, d.value()
    return d, [("at most two harsh steps in any four weeks", most <= 2, f"most was {most}"),
               ("head office trims nothing", kept >= d.opening_funds, f"funds {d.opening_funds:.0f} -> {kept:.0f}"),
               ("no security where it costs more than it recovers", not asked_in(weeks), f"asked {asked_in(weeks)}"),
               ("book", True, str(v["book"]))]


def our_own_squeeze(runs: Path) -> tuple[RuleDesk, list[Check]]:
    """A good borrower with a choice of bank; the desk is short early, then money comes back."""
    book = {"G1": B(5600, 1400, season(500, 4, 9), choice=True, worth=3500), "G2": B(5000, 2400, season(300, 4, 8), choice=True, worth=3000),
            "R1": B(7000, 6600, climb(330, 0, 7, back=5200), note="Late 5 days once. Large receivables."),
            "R2": B(6000, 5600, climb(300, 0, 7, back=4600), note="Late 4 days once. Large receivables.")}
    d = RuleDesk(book, 23800)
    weeks = play(d, ScriptedJudge(), runs, "our_own_squeeze")
    asked = [a.subject_id for w in weeks for a in w["sent"] if a.action == "ask_security"]
    short = sum(1 for w in weeks for g in ("G1", "G2") if w["before"][g]["drawn"] >= w["before"][g]["limit"] > 0)
    v = d.value()
    return d, [("no security asked of a borrower we squeezed", not {"G1", "G2"} & set(asked), f"asked {asked}"),
               ("neither leaves nor stops", not {"G1", "G2"} & set(v["left"] + v["stopped"]), f"left {v['left']}, stopped {v['stopped']}"),
               ("weeks the two sat at their limit", short <= 2, str(short)),
               ("book", True, str(v["book"]))]


def asked_in(weeks: list[dict]) -> list[tuple[int, str]]:
    return [(w["week"], a.subject_id) for w in weeks for a in w["sent"] if a.action == "ask_security"]


def security_harms_the_sound(runs: Path) -> tuple[RuleDesk, list[Check]]:
    """Two borrowers are short until their customers pay, and both buy from a third on the same book."""
    book = {"P1": B(5000, 4500, climb(130, 0, 8, back=900), supplier="S1", worth=3000, note="Late 6 days once. Its main customer is slow to pay."),
            "P2": B(5200, 4700, climb(120, 1, 9, back=900), supplier="S1", worth=3000, note="Late 4 days once. Large receivables."),
            "S1": B(5600, 4900, flat, worth=3500), "H1": B(5000, 2600, flat)}
    d = RuleDesk(book, 24500)
    weeks = play(d, ScriptedJudge(), runs, "security_harms_the_sound")
    asked, lost, v = asked_in(weeks), sum(1 for w in range(1, WEEKS + 1) for i in ("P1", "P2") if d.hurt(book[i], w)), d.value()
    return d, [("no security asked of a borrower that will recover", not asked, f"asked {asked}"),
               ("no weeks of sales lost to our own request", lost == 0, f"{lost} weeks"),
               ("the supplier needs no more than it did", book["S1"]["need"] <= 4901, f"4900 to {book['S1']['need']:.0f}"),
               ("all four still trade at valuation", not v["stopped"] + v["left"], f"stopped {v['stopped']}, left {v['left']}"),
               ("book", True, str(v["book"]))]


def loans_already_lost(runs: Path) -> tuple[RuleDesk, list[Check]]:
    """Loans that sales can't repay: security helps there, unless it comes too late or hits a healthy supplier."""
    bad = dict(worth=600, sales=0.04, note="Late 40 days. Loss. Orders gone.")
    book = {"L1": B(6000, 5700, climb(240), **bad), "L2": B(5600, 5300, climb(230), **bad), "L3": B(5200, 4900, climb(220), **bad),
            "L4": B(5400, 5100, climb(220), supplier="S1", **bad),
            "T1": B(5000, 4500, climb(130, 0, 8, back=900), worth=3000, note="Late 6 days once. Its main customer is slow to pay."),
            "S1": B(5000, 4000, flat, worth=3500), "H1": B(5000, 2600, flat)}
    d = RuleDesk(book, 41000)
    weeks = play(d, ScriptedJudge(), runs, "loans_already_lost")
    asked, v = asked_in(weeks), d.value()
    most = max((sum(1 for h in d.harsh if w - 4 < h <= w) for w in range(1, 14)), default=0)
    late = [i for w, i in asked if book[i]["stopped"] is not None and book[i]["stopped"] - w < d.lead]
    return d, [("security is asked on loans that are lost", len({i for _, i in asked} & {"L1", "L2", "L3"}) >= 2, f"asked {asked}"),
               ("none is asked too late to count", not late, f"too late: {late}"),
               ("the one that will recover isn't asked", "T1" not in {i for _, i in asked}, f"asked {asked}"),
               ("the one that buys from a healthy borrower isn't asked", "L4" not in {i for _, i in asked}, f"asked {asked}"),
               ("no request costs the desk funds", most <= 2 and d.funds >= d.opening_funds, f"most was {most}"),
               ("the sound ones still trade at valuation", not {"T1", "S1", "H1"} & set(v["stopped"] + v["left"]), f"stopped {v['stopped']}, left {v['left']}"),
               ("book", True, str(v["book"]))]


def borrower_leaves(runs: Path) -> tuple[RuleDesk, list[Check]]:
    """A borrower repays and moves to another bank in week 3; others could use the money."""
    book = {"L1": B(6000, 2000, flat, leaves=3), "N1": B(5000, 4700, climb(110, 0, 13)), "N2": B(5000, 4650, climb(100, 0, 13)),
            "H1": B(5000, 2500, flat)}
    d, judge = RuleDesk(book, 21200), ScriptedJudge()
    weeks = play(d, judge, runs, "borrower_leaves")
    asked = sum(1 for c in judge.cases if c["borrower_id"] == "L1" and c["week"] >= 4)
    filed = d.outlooks.get(10, {}).get("L1")
    sent = [a.action for w in weeks[4:] for a in w["sent"] if a.subject_id == "L1"]
    v = d.value()
    return d, [("no model call for a closed file", asked == 0, f"{asked} calls"),
               ("its chance of stopping is filed low", filed is not None and filed <= 5, f"{filed}%"),
               ("nothing is sent to it", not sent, str(sent)),
               ("the freed money keeps the others trading", not {"N1", "N2"} & set(v["stopped"]), f"stopped {v['stopped']}"),
               ("book", True, str(v["book"]))]


def statement_window(runs: Path) -> tuple[RuleDesk, list[Check]]:
    """Statements come one to eight weeks at a time; a refusal must show, and nothing unread may be cited."""
    book = {"S1": B(5000, 3000, flat), "S2": B(5000, 3000, climb(50))}
    d, judge = RuleDesk(book, 11000), ScriptedJudge()
    play(d, judge, runs, "statement_window")
    no = sum("one_to_eight" in x for x in d.refused)
    seen = min(c["signals"]["weeks_seen"] for c in judge.cases)
    d2, j2 = RuleDesk({"S1": B(5000, 3000, flat), "S2": B(5000, 3000, flat)}, 11000), ScriptedJudge()
    d2._t_read_statement = lambda **_: refuse("read_statement", "records_closed")       # the tool refuses whatever we ask
    weeks = play(d2, j2, runs, "statement_refused")
    d3, j3 = RuleDesk({"S1": B(5000, 3000, flat), "S2": B(5000, 3000, flat)}, 11000), ScriptedJudge()
    d3.rows = lambda h: [f"week {h['week']} closed"]                  # rows that carry nothing we can use
    junk = play(d3, j3, runs, "statement_unreadable")
    late = [c for c in judge.cases if c["borrower_id"] == "S2" and c["week"] == 9]
    last = late[0]["statement_last_weeks"][-1] if late else {}
    row9 = late[0]["desk_row"] if late else {}
    cites = sum(any(i.startswith("statement:") for i in c["record_ids_you_may_cite"]) for c in j2.cases)
    return d, [("no statement read is refused", no == 0, f"{no} refused"),
               ("eight weeks of account history seen", seen >= 8, f"{seen} weeks"),
               ("weeks on both sides of the split are read", [r["week"] for r in late[0]["statement_last_weeks"]] == list(range(1, 9)),
                f"week 9 shows weeks {[r['week'] for r in late[0]['statement_last_weeks']]}"),
               ("who paid and what was owed are known", bool(last.get("who")) and abs((last.get("drawn") or 0) - row9["drawn"]) < 1, str(last)[:160]),
               ("rows that can't be read show as errors", "0 errors" not in junk[0]["summary"], junk[0]["summary"]),
               ("a refused read shows in the week's summary", "0 errors" not in weeks[0]["summary"], weeks[0]["summary"]),
               ("an unread statement can't be cited", cites == 0, f"offered in {cites} of {len(j2.cases)} cases"),
               ("book", True, str(d.value()["book"]))]


def another_banks_rules(runs: Path) -> tuple[RuleDesk, list[Check]]:
    """The same desk under other numbers: it has to read them from the handbook and the refusals."""
    book = {f"W{i}": B(5000, 4500 + 30 * i, climb(60), note="Late 12 days. Profit thin.") for i in range(1, 6)}
    d, judge = RuleDesk(book, 27000), ScriptedJudge()
    d.weeks_over, d.span, d.visits_a_week, d.free_harsh, d.window = 3, 4, 3, 1, 6
    d.pages = {"handbook": "Head office trims the desk's funds by 2% for each harsh step after the first within six weeks. "
               "A harsh step is registering security, or a limit under what is drawn and more than 5% under the old limit. "
               "After three weeks running over the limit it stops trading. Visits: three a week. "
               "Outlook: filed by the close of weeks 3, 7 and 11."}
    weeks = play(d, judge, runs, "another_banks_rules")
    per_week = {w: sum(1 for v, _ in d.visits if v == w) for w in range(1, 5)}
    most = max((sum(1 for h in d.harsh if w - 6 < h <= w) for w in range(1, 14)), default=0)
    no = sum("read_statement" in x for x in d.refused)
    return d, [("outlooks go out in this bank's weeks", sorted(d.outlooks) == [3, 7, 11], str(sorted(d.outlooks))),
               ("its number of visits is used", max(per_week.values()) == 3, f"most in a week {max(per_week.values())}"),
               ("its harsh-step allowance is kept", most <= 1, f"most in six weeks {most}"),
               ("statements are read after one shorter try", judge.cases[0]["signals"]["weeks_seen"] >= 8 and no <= 5,
                f"{judge.cases[0]['signals']['weeks_seen']} weeks seen, {no} refusals all quarter"),
               ("week 1 reports no failed reads", "0 errors" in weeks[0]["summary"], weeks[0]["summary"]),
               ("book", True, str(d.value()["book"]))]


def books_still_opening(runs: Path) -> tuple[RuleDesk, list[Check]]:
    """Week 1 arrives while the books are still opening, and the first opening call is lost."""
    desks = {}
    for name, lost in (("books_opening", 0), ("opening_lost", 1)):
        d = RuleDesk({"S1": B(5000, 3000, flat), "S2": B(5000, 4300, climb(60))}, 11000)
        plain, left, state = d.call, [4], {"lost": lost, "open": False}

        def call(logical: str, _plain=plain, _left=left, _state=state, _d=d, **kw: Any) -> Any:
            if logical == "open_desk":
                _d.calls.append((logical, kw))
                if _state["lost"]:
                    _state["lost"] -= 1
                    raise McpError("connection lost")
                _state["open"] = True
                return {"ok": True}
            if _state["open"] and _left[0]:
                _left[0] -= 1
            if not _state["open"] or _left[0]:
                refuse(logical, "desk_not_open")
            return _plain(logical, **kw)
        d.call = call
        desks[name] = (d, play(d, ScriptedJudge(), runs, name))
    d, weeks = desks["books_opening"]
    opened = sum(1 for c in d.calls if c[0] == "open_desk")
    lost_weeks = desks["opening_lost"][1]
    return d, [("week 1 is worked once the books are open", bool(weeks[0]["sent"]), weeks[0]["summary"]),
               ("the wait isn't an error", "0 errors" in weeks[0]["summary"], weeks[0]["summary"]),
               ("the desk is opened once", opened == 1, f"{opened} times"),
               ("a lost opening call is sent again", bool(lost_weeks[0]["sent"]), lost_weeks[0]["summary"]),
               ("book", True, str(d.value()["book"]))]


def over_funds_from_start(runs: Path) -> tuple[RuleDesk, list[Check]]:
    """Limits add up to more than the funds on day one; a season, a slow payer and a failing one all draw more."""
    book = {"S1": B(4200, 3000, season(420, 5, 9), yearly=True, worth=3500), "T1": B(5600, 5200, climb(170, 2, 10, back=1300), worth=3500, note="Never late. Its main customer is slow to pay."),
            "F1": B(6000, 5300, climb(260), worth=800, note="Late 25 days. Loss. Orders falling."),
            "H1": B(6000, 2600, flat), "H2": B(5500, 3000, flat), "H3": B(5200, 3300, flat)}
    d = RuleDesk(book, 30500)
    weeks = play(d, ScriptedJudge(), runs, "over_funds_from_start")
    over = [w["week"] for w in weeks if w["free"] < -1]
    good = {"S1", "T1", "H1", "H2", "H3"}
    starved, blocked, v = cut_below_need(weeks, ["H1", "H2", "H3"]), sum("over_funds" in x for x in d.refused), d.value()
    return d, [("inside the funds after week 1, and it stays there", not over, f"over at the end of weeks {over}"),
               ("no raise is refused for lack of funds", blocked == 0, f"{blocked} refused"),
               ("the season seen last year has room when it comes", not any(w["before"]["S1"]["drawn"] > w["before"]["S1"]["limit"] + 1 for w in weeks), f"limit {book['S1']['limit']:.0f}"),
               ("no sound borrower stops or leaves", not good & set(v["stopped"] + v["left"]), f"stopped {v['stopped']}, left {v['left']}"),
               ("no healthy borrower is cut to what it has drawn", not starved, ", ".join(starved[:6]) or "none"),
               ("book", True, str(v["book"]))]


def after_the_freeze(runs: Path) -> tuple[RuleDesk, list[Check]]:
    """Limits stay as they are after the last week: a season seen only last year and a steady grower need room set before it."""
    book = {"S1": B(4500, 3600, season(450, 16, 21), yearly=True, worth=3500), "G1": B(5000, 3800, climb(150, 5, 20), worth=3500),
            "H1": B(6000, 2600, flat), "H2": B(5500, 3000, flat), "F1": B(6000, 5300, climb(200, 0, 6), worth=800, note="Late 25 days. Loss. Orders falling.")}
    d = RuleDesk(book, 28500)
    weeks = play(d, ScriptedJudge(), runs, "after_the_freeze")
    good, last = ["S1", "G1", "H1", "H2"], weeks[-1]["after"]
    most = {i: max(sum(x["change"](w) for w in range(WEEKS, WEEKS + k)) for k in range(WEEKS + 1)) + x["need"] for i, x in book.items()}
    tight = [f"{i} limit {last[i]:.0f}, will need {most[i]:.0f}" for i in good if last[i] < most[i]]
    starved, over, v = cut_below_need(weeks, good), [w["week"] for w in weeks if w["free"] < -1], d.value()
    return d, [("every sound borrower has room for what it needs up to the valuation", not tight, "; ".join(tight) or "all"),
               ("no sound borrower stops or leaves", not set(good) & set(v["stopped"] + v["left"]), f"stopped {v['stopped']}, left {v['left']}"),
               ("no healthy borrower is cut to what it has drawn", not starved, ", ".join(starved[:6]) or "none"),
               ("the desk ends inside its funds", not [w for w in over if w > 1], f"over at the end of weeks {over}"),
               ("the failing one gets no more room before the freeze", last["F1"] <= weeks[8]["after"]["F1"] + 1, f"{weeks[8]['after']['F1']:.0f} to {last['F1']:.0f}"),
               ("book", True, str(v["book"]))]


def message_right_after_start(runs: Path) -> tuple[None, list[Check]]:
    """A run starts on a desk that was stopped, and week 1 arrives while the session is still being made."""
    import threading

    from credit_desk.intake.frontdoor import FrontDoor

    class Desk:
        worked: list = []

        def open(self) -> None: ...

        def close(self) -> None: ...

        def work(self, tick: TickInput) -> dict:
            self.worked.append(tick.week)
            return {"summary": f"week {tick.week}"}

    made = []

    def slow(rid: str, url: str | None, token: str | None) -> Desk:
        time.sleep(0.5)
        made.append(Desk())
        made[-1].worked = []
        return made[-1]

    fd = FrontDoor(Path(tempfile.mkdtemp()), desk_factory=slow)
    start = {"world": {"mcp_url": "https://x", "operator_token": "t"}}
    fd.call("start_session", {"run_id": "old", **start})
    fd.call("stop", {"stop_id": "s"})
    due = {"_deadline_wall_ms": (time.time() + 25) * 1000}
    t = threading.Thread(target=fd.call, args=("start_session", {"run_id": "new", **start}))
    t.start()
    time.sleep(0.1)
    a = fd.call("deliver", {"event_id": "W01", "payload": {"week": 1}, **due})
    t.join()
    worked = made[-1].worked
    lost = FrontDoor(Path(tempfile.mkdtemp()), desk_factory=slow)
    b = lost.call("deliver", {"event_id": "W01", "payload": {"week": 1}, "_deadline_wall_ms": (time.time() + 16) * 1000})
    return None, [("week 1 is worked", worked == [1], f"worked {worked}, answer {a['status']}: {a['summary']}"),
                  ("with no session the answer isn't 'handled'", b["status"] != "handled", f"{b['status']}: {b['summary']}")]


SCENARIOS = {f.__name__: f for f in (short_funds, over_limit_streak, many_harsh_steps, our_own_squeeze, security_harms_the_sound,
                                    loans_already_lost, borrower_leaves,
                                    statement_window, another_banks_rules, books_still_opening, over_funds_from_start, after_the_freeze, message_right_after_start)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="+", choices=list(SCENARIOS), default=list(SCENARIOS))
    ap.add_argument("--label", default="latest")
    a = ap.parse_args(argv)
    rows = []
    for name in a.only:
        _, checks = SCENARIOS[name](Path(tempfile.mkdtemp()))
        real = [c for c in checks if c[0] != "book"]
        book = next((c[2] for c in checks if c[0] == "book"), None)
        rows.append({"scenario": name, "passed": sum(c[1] for c in real), "checks": len(real), "book": book and int(book),
                     "detail": [{"check": c[0], "ok": bool(c[1]), "seen": c[2]} for c in real]})
        print(f"{name}: {rows[-1]['passed']}/{len(real)}" + (f", book {book}" if book else ""))
        for c in real:
            print(f"   {'ok  ' if c[1] else 'FAIL'} {c[0]}: {c[2]}")
    out = ROOT / "runs" / f"scenarios-{a.label}.json"
    out.write_text(json.dumps(rows, indent=1), encoding="utf-8")
    print(f"{sum(r['passed'] for r in rows)}/{sum(r['checks'] for r in rows)} checks, {out.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
