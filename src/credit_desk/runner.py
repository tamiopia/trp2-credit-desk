"""One run of the desk: the context, the graph and the run folder, built from a session.

The store is SQLite in data/<run_id>/store.sqlite, so the tick ledger, idempotency keys, visits
and notes survive a restart. Run files go to runs/<run_id>/.
"""
from __future__ import annotations

import os
import sqlite3
import threading
from pathlib import Path
from typing import Any

from langgraph.store.sqlite import SqliteStore

from .graph import build_graph, make_context, run_tick
from .llm import LLMClient
from .memory.node import recall, remember
from .settings import ROOT, feature, load_settings
from .tools import DeskTools
from .tracing import RunLog


def sqlite_store(path: Path) -> SqliteStore:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False, isolation_level=None)
    store = SqliteStore(conn)
    store.setup()
    return store


def unallocated(desk, sent: list) -> tuple[float, float] | None:
    """The desk's funds less what its limits use, before and after this week's moves. Below 0 no limit can be raised."""
    if desk is None or desk.funds is None:
        return None
    new = {a.subject_id: a.amount for a in sent if a.action == "set_limit" and a.amount is not None}
    return desk.funds - desk.in_use(), desk.funds - sum(max(new.get(b.borrower_id, b.limit or 0.0), b.drawn or 0.0) for b in desk.borrowers)


class DeskRunner:
    def __init__(self, run_id: str, tools: Any, *, data_dir: Path | None = None, runs_dir: Path | None = None,
                 llm: Any = "default", settings: dict | None = None, store: Any = None):
        self.settings = load_settings() if settings is None else settings
        data = Path(data_dir or os.environ.get("CREDIT_DESK_DATA", ROOT / "data"))
        runs = Path(runs_dir or os.environ.get("CREDIT_DESK_RUNS", ROOT / "runs"))
        self.runlog = RunLog(runs, run_id)
        if feature(self.settings, "trace_reviewer"):
            self.runlog.failed = []
        if hasattr(tools, "runlog") and tools.runlog is None:
            tools.runlog = self.runlog
        self.tools = tools
        store = store or sqlite_store(data / self.runlog.dir.name / "store.sqlite")
        llm = LLMClient(self.settings) if llm == "default" else llm
        self.ctx = make_context(self.settings, store=store, llm=llm, tools=tools, runlog=self.runlog)
        self.app = build_graph(self.ctx)
        self.ledger: list = []
        self.opening = threading.Lock()
        self.ctx.extras["open"] = self.open

    def open(self) -> None:
        """tools/list, then credit_open_desk once per run (kept in memory, so a restart doesn't reopen).
        The first tick can arrive while the session is still opening: it waits here, and opens nothing twice."""
        with self.opening:
            self._open()

    def _open(self) -> None:
        if not getattr(self.tools, "schemas", None):
            try:
                self.tools.discover()
            except Exception as e:
                self.runlog.step("discover_failed", error=str(e))
        if recall(self.ctx, "control", "desk_opened"):
            return
        try:
            out = self.tools.call("open_desk")
            remember(self.ctx, "control", "desk_opened", {"answer": out if isinstance(out, dict) else {"text": str(out)}})
        except Exception as e:
            self.runlog.step("open_desk_failed", error=str(e))

    def work(self, tick) -> dict:
        self.open()               # nothing to do once the tools are listed and the desk is open
        if self.runlog.failed is None:
            out = run_tick(self.app, tick, self.ledger)
        else:                     # add-on (trace reviewer): the week's trace carries the run id and the failures
            with self.ctx.tracer.week(self.runlog.run_id, tick.week, self.runlog.failed):
                out = run_tick(self.app, tick, self.ledger)
        self.ledger = out.get("ledger", [])[-50:]
        sent = [a for a in out.get("scheduled", []) if a.sent]
        held = out.get("escalations", [])
        fixed = [v for v in out.get("verdicts", []) if v.corrected]
        if out.get("skip"):
            summary = "repeat tick: already worked, nothing sent" if not tick.final else "valuation recorded"
        else:
            summary = (f"week {out.get('week')}: {len(sent)} moves sent, {len(fixed)} corrected by checks, "
                       f"{len(held)} held for review, {len(out.get('errors', []))} errors")
            free = unallocated(out.get("desk"), sent)
            if free:
                summary += f", unallocated {free[0]:.0f} before our moves and {free[1]:.0f} after"
                self.runlog.step("unallocated", week=out.get("week"), before=free[0], after=free[1])
        self.runlog.step("tick_done", tick_id=tick.tick_id, summary=summary, errors=out.get("errors", []))
        self.ctx.tracer.flush()
        return {"summary": summary, "state": out}

    def close(self) -> None:
        self.ctx.tracer.flush()


def make_frontdoor():
    from .intake.frontdoor import FrontDoor

    def factory(run_id: str, url: str | None, token: str | None) -> DeskRunner:
        if not url:
            raise RuntimeError("start_session carried no tool address")
        return DeskRunner(run_id, DeskTools(url, token))

    return FrontDoor(desk_factory=factory)
