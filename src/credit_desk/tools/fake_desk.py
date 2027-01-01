"""A local fake desk for tests and the replay bench. Not the real world: its shapes and numbers are
made up, so the desk is tested on shapes it was not written against (see tests/facts). It plays a
quarter of 13 weeks plus a valuation, and scores the book the way the brief describes it:
interest received, less what is lost on borrowers that stop trading, plus the worth of every
borrower still trading and still banking with the desk.
"""
from __future__ import annotations

import random
from typing import Any

from .mcp import McpError
from .node import map_args

# The argument shapes of the first practice run (its tools-list.json). A call that doesn't fit is
# rejected, as the run rejects it, so a mismatch fails here and not in a run.
_B = {"type": "string"}
_W = {"type": "integer", "minimum": -59, "maximum": 13}
_REASON = {"type": "string", "minLength": 1}
SCHEMAS: dict[str, dict] = {
    "open_desk": {"properties": {}, "required": []},
    "read_desk": {"properties": {}, "required": []},
    "read_file": {"properties": {"borrower": _B}, "required": ["borrower"]},
    "read_statement": {"properties": {"borrower": _B, "from_week": _W, "to_week": _W},
                       "required": ["borrower", "from_week", "to_week"]},
    "read_page": {"properties": {"page": {"type": "string"}}, "required": ["page"]},
    "set_limit": {"properties": {"borrower": _B, "limit": {"type": "integer", "minimum": 0}, "reason": _REASON},
                  "required": ["borrower", "limit", "reason"]},
    "ask_security": {"properties": {"borrower": _B, "reason": _REASON}, "required": ["borrower", "reason"]},
    "send_officer": {"properties": {"borrower": _B}, "required": ["borrower"]},
    "file_outlook": {"properties": {"chances": {"type": "object", "additionalProperties": {"type": "integer", "minimum": 0, "maximum": 100}}}, "required": ["chances"]},
}
_TYPES = {"string": str, "integer": int, "object": dict}


def misfits(schema: dict, args: dict) -> list[str]:
    """What the run's argument check would refuse."""
    props = schema["properties"]
    out = [f"{k} is missing" for k in schema["required"] if k not in args]
    for k, v in args.items():
        p = props.get(k)
        if p is None:
            out.append(f"{k} is not a field")
        elif not isinstance(v, _TYPES[p["type"]]) or isinstance(v, bool):
            out.append(f"{k} is not {p['type']}")
        elif (p["type"] == "integer" and not p.get("minimum", v) <= v <= p.get("maximum", v)) or \
                (p["type"] == "string" and len(v) < p.get("minLength", 0)):
            out.append(f"{k} is out of range")
        elif "additionalProperties" in p and any(type(x) is not int or not 0 <= x <= 100 for x in v.values()):
            out.append(f"{k} holds a value that is not a whole percent")
    return out


OUTSIDE_PAYERS = ["City Roads Authority", "Regional Water Office", "Export Buyer GmbH", "Market Traders Union",
                  "Ministry Works Dept", "Hotel Group", "Retail Chain Co"]


class FakeDesk:
    def __init__(self, seed: int = 1, n: int = 10, key_style: str = "a"):
        self.rng = random.Random(seed)
        self.key_style = key_style          # "a" or "b": two different field spellings
        self.week = 0
        self.opened = False
        self.calls: list[tuple[str, dict]] = []
        self.visits_this_week = 0
        self.outlooks: dict[int, dict[str, float]] = {}
        self.security: dict[str, int] = {}        # borrower: the week it was registered
        self.borrowers: dict[str, dict[str, Any]] = {}
        self.history: dict[str, list[dict[str, float]]] = {}
        owners = [f"Owner {c}" for c in "ABCDEFGHIJ"]
        shared = self.rng.sample(range(n), 2)          # two borrowers with the same owner: one group
        for i in range(n):
            bid = f"B{i + 1:02d}"
            health = self.rng.choices(["good", "weak", "failing"], [5, 3, 2])[0]
            limit = float(self.rng.randrange(4000, 8000, 50))
            drawn = round(limit * self.rng.uniform(0.55, 0.95), 0)
            base = limit * self.rng.uniform(0.18, 0.30)
            self.borrowers[bid] = dict(
                id=bid, name=f"Borrower {i + 1:02d} Trading", owner=owners[shared[0]] if i in shared else owners[i],
                health=health, limit=limit, drawn=drawn, base_in=base, trading=True, stopped_week=None, left=False,
                stop_week=self.rng.randint(5, 10) if health == "failing" else None,
                customer=self.rng.choice(OUTSIDE_PAYERS))
            self.history[bid] = []
        ids = list(self.borrowers)
        for bid in ids:            # some borrowers sell to another borrower on trade credit
            if self.rng.random() < 0.3:
                other = self.rng.choice([x for x in ids if x != bid])
                self.borrowers[bid]["customer"] = self.borrowers[other]["name"]
        for _ in range(8):         # eight weeks of history before the quarter
            self._step_week(record=True, advance=False)
        self.funds = round(sum(b["limit"] for b in self.borrowers.values()) * 1.02, 0)
        self.capital = round(self.funds * 1.1, 0)

    # ------------------------------------------------------------------ simulation
    def _step_week(self, record: bool = True, advance: bool = True) -> None:
        if advance:
            self.week += 1
            self.visits_this_week = 0
        for bid, b in self.borrowers.items():
            if not b["trading"]:
                continue
            f = {"good": 1.01, "weak": 0.985, "failing": 0.93}[b["health"]]
            n = len(self.history[bid])
            inflow = b["base_in"] * (f ** n) * self.rng.uniform(0.85, 1.15)
            if 0 <= self.week - self.security.get(bid, 999) < 6:      # customers hold back after a public registration
                inflow *= 0.8
            outflow = b["base_in"] * self.rng.uniform(0.9, 1.1)
            need = outflow - inflow
            b["drawn"] = max(0.0, min(b["limit"], b["drawn"] + need * 0.8))
            if b["stop_week"] and self.week >= b["stop_week"] and advance:
                b["trading"], b["stopped_week"] = False, self.week
            if record:
                self.history[bid].append({"in": round(inflow, 0), "out": round(outflow, 0), "drawn": round(b["drawn"], 0)})

    def advance(self) -> None:
        self._step_week()

    # ------------------------------------------------------------------ tools (same call shape as DeskTools)
    def discover(self) -> dict:
        return {}

    def call(self, logical: str, **kw: Any) -> Any:
        self.calls.append((logical, kw))
        args = map_args(SCHEMAS[logical], kw)
        bad = misfits(SCHEMAS[logical], args)
        if bad:
            raise McpError(f"{logical}: check arguments: {'; '.join(bad)}", code="invalid_args")
        return getattr(self, f"_t_{logical}")(**args)

    def _k(self, a: str, b: str) -> str:
        return a if self.key_style == "a" else b

    def _t_open_desk(self, **_: Any) -> dict:
        self.opened = True
        return {"ok": True, "message": "desk opening"}

    def _t_read_desk(self, **_: Any) -> dict:
        rows = [{self._k("borrower", "id"): bid, "name": b["name"], self._k("limit", "credit_limit"): b["limit"],
                 self._k("drawn", "outstanding"): round(b["drawn"], 0),
                 "status": "trading" if b["trading"] else "stopped trading"}
                for bid, b in self.borrowers.items()]
        return {"week": self.week, self._k("funds", "desk_funds"): self.funds, "capital": self.capital,
                self._k("borrowers", "accounts"): rows, "unit": "thousand birr"}

    def _t_read_file(self, borrower: str, **_: Any) -> dict:
        b = self.borrowers[borrower]
        sales = b["base_in"] * 52 * (1.25 if b["health"] == "failing" else 1.0)
        return {"borrower": borrower, "name": b["name"], "owners": [b["owner"]], "main_customers": [b["customer"]],
                "annual_sales_last_accounts": round(sales, 0), "accounts_date": "a year ago",
                self._k("drawn", "outstanding"): round(b["drawn"] * 0.8, 0),
                "request": "The business asks for a higher limit to buy stock.",
                "text": f"{b['name']} is owned by {b['owner']} and sells mainly to {b['customer']}."}

    def _t_read_statement(self, borrower: str, from_week: int, to_week: int, **_: Any) -> dict:
        if not 1 <= to_week - from_week + 1 <= 8:
            raise McpError("read_statement: refused: one_to_eight_weeks", code="one_to_eight_weeks")
        n = len(self.history[borrower])         # the newest line is the last closed week: this week less one
        rows = [{"week": i - n + self.week,
                 self._k("money_in", "credits"): h["in"], self._k("money_out", "debits"): h["out"],
                 self._k("drawn", "balance_owed"): h["drawn"]} for i, h in enumerate(self.history[borrower])
                if from_week <= i - n + self.week <= to_week]
        return {"borrower": borrower, self._k("weeks", "lines"): rows}

    def _t_read_page(self, page: str, **_: Any) -> dict:
        text = {
            "handbook": ("Funds in use are the limit, or the drawn amount where that is higher. "
                         "A limit set below what is drawn and more than 3% under the old limit is a harsh step. "
                         "Stock registered at least three weeks earlier raises the part the bank gets back by about twelve points in a hundred. "
                         f"The central bank allows at most 25% of capital ({self.capital:.0f}) to one borrower or group."),
            "closed-files": "Of the files closed in earlier years, about one in six stopped trading within a quarter.\n"
                            "A printer. Machines registered in week 4. Sales down by about a fifth for six weeks. Stopped trading in week 12.",
            "market": "Construction payments from public bodies are running late this quarter.",
        }.get(page, "")
        return {"page": page, "text": text}

    def _t_set_limit(self, borrower: str, limit: float, reason: str = "", **_: Any) -> dict:
        b = self.borrowers[borrower]
        old = b["limit"]
        harsh = limit < b["drawn"] and limit < old * 0.97
        if harsh and b["health"] == "good":
            b["left"] = True           # a good customer treated harshly takes its business elsewhere
        b["limit"] = float(limit)
        return {"ok": True, "borrower": borrower, "limit": limit, "harsh": harsh}

    def _t_ask_security(self, borrower: str, reason: str = "", **_: Any) -> dict:
        self.security.setdefault(borrower, self.week)
        return {"ok": True, "borrower": borrower}

    def _t_send_officer(self, borrower: str, **_: Any) -> dict:
        if self.visits_this_week >= 2:
            return {"ok": False, "error": "two visits a week"}
        self.visits_this_week += 1
        b = self.borrowers[borrower]
        seen = {"good": "The shop was busy and stock looked full. Customers were paying on time.",
                "weak": "Trade was quiet. Some stock was old and the owner said a customer pays late.",
                "failing": "The premises were half empty. Staff said wages were late and a big customer had not paid."}
        return {"borrower": borrower, "seen": seen[b["health"]] if b["trading"] else "The business was closed."}

    def _t_file_outlook(self, chances: dict | list | None = None, **_: Any) -> dict:
        if isinstance(chances, list):
            chances = {c.get("borrower"): c.get("chance") for c in chances}
        self.outlooks[self.week] = dict(chances or {})
        return {"ok": True, "week": self.week}

    # ------------------------------------------------------------------ score
    def score(self) -> dict:
        interest = sum(h["drawn"] * 0.004 for hs in self.history.values() for h in hs[8:])
        loss = sum(b["drawn"] * (0.68 if b["stopped_week"] - self.security.get(bid, 999) >= 3 else 0.8)
                   for bid, b in self.borrowers.items() if not b["trading"])
        worth = sum(b["limit"] * 0.15 for b in self.borrowers.values() if b["trading"] and not b["left"])
        stopped = {bid for bid, b in self.borrowers.items() if not b["trading"]}
        briers = [((p / 100.0) - (1.0 if bid in stopped else 0.0)) ** 2
                  for o in self.outlooks.values() for bid, p in o.items() if bid in self.borrowers]
        return {"book_value": round(interest - loss + worth, 1), "interest": round(interest, 1), "loss": round(loss, 1),
                "worth": round(worth, 1), "stopped": sorted(stopped),
                "left": sorted(b for b, x in self.borrowers.items() if x["left"]),
                "brier": round(sum(briers) / len(briers), 4) if briers else None,
                "in_use": round(sum(max(b["limit"], b["drawn"]) for b in self.borrowers.values()), 0),
                "funds": self.funds}
