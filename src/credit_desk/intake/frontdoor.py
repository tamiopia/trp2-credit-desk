"""The operator contract's front door, operator@1.0.0: describe, start_session, deliver, status, stop.

deliver only checks the tick ledger and queues the tick, then answers; a worker thread works the
week (Week 2 lesson: runs were lost because the endpoint answered too slowly). It waits for the week
until shortly before the message's own deadline, so most answers say "handled". A week still in the
queue when a newer tick arrives is dropped: the desk has moved on, and the newer tick works it as it is.
A repeat of start_session, deliver or stop gets its first answer back and does nothing new. Every run
uses the same week ids, so answers are kept per run: a new run never gets an earlier run's answer.

The transport is the Week 3 relay worker (connects out, polls the relay inbox), see relay.py.
"""
from __future__ import annotations

import json
import os
import queue
import re
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from .. import __version__
from ..schemas import RawEvent, TickInput
from .relay import log

FINAL_WORDS = re.compile(r"valu|final|quarter[_ .-]?(over|closed|end)|closed|ended", re.I)
FINAL_ID = re.compile(r"(^|[-_.:])(end|final|valuation)$", re.I)     # e.g. an id that ends in "-END"


def find_url_token(args: dict) -> tuple[str | None, str | None]:
    """start_session gives the run's tool address and a token; their field names are found, not assumed."""
    url = token = None

    def walk(o: Any, depth: int = 0) -> None:
        nonlocal url, token
        if depth > 4 or not isinstance(o, dict):
            return
        for k, v in o.items():
            kl = str(k).lower()
            if isinstance(v, str):
                if url is None and ("url" in kl or "address" in kl or "endpoint" in kl) and v.startswith("http"):
                    url = v
                if token is None and "token" in kl and v:
                    token = v
            elif isinstance(v, dict):
                walk(v, depth + 1)
    walk(args)
    return url, token


def tick_from(args: dict) -> TickInput:
    ev = dict(args.get("event") or args)
    payload = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    eid = str(ev.get("event_id") or ev.get("id") or ev.get("idempotency_key") or uuid.uuid4())
    kind = str(ev.get("kind") or ev.get("type") or payload.get("kind") or "tick")
    week = None
    for src in (payload, ev):
        for k in ("week", "desk_week", "week_number"):
            if isinstance(src.get(k), (int, float)) or (isinstance(src.get(k), str) and str(src[k]).isdigit()):
                week = int(src[k])
                break
        if week is not None:
            break
    final = bool(FINAL_WORDS.search(kind) or (week is None and FINAL_ID.search(eid)) or payload.get("final") or payload.get("valued") or ev.get("final"))
    return TickInput(tick_id=eid, at=str(ev.get("virtual_now") or ""), week=week, final=final,
                     events=[RawEvent(event_id=eid, kind=kind, payload=payload)])


class Answers:
    """First answers kept on disk, so a repeat after a restart gets the same answer."""

    def __init__(self, path: Path):
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.execute("create table if not exists answers (k text primary key, v text)")
        self.db.commit()
        self.lock = threading.Lock()

    def get(self, k: str) -> dict | None:
        with self.lock:
            row = self.db.execute("select v from answers where k=?", (k,)).fetchone()
        return json.loads(row[0]) if row else None

    def put(self, k: str, v: dict) -> dict:
        with self.lock:
            self.db.execute("insert or replace into answers values (?,?)", (k, json.dumps(v)))
            self.db.commit()
        return v


class FrontDoor:
    def __init__(self, data_dir: str | Path | None = None, desk_factory=None):
        self.data = Path(data_dir or os.environ.get("CREDIT_DESK_DATA", "data"))
        self.data.mkdir(parents=True, exist_ok=True)
        self.answers = Answers(self.data / "frontdoor.sqlite")
        self.desk_factory = desk_factory      # (run_id, url, token) -> runner with .work(tick) and .open()
        self.runner = None
        self._describe: dict | None = None
        self.session: dict = self.answers.get("session:current") or {}
        self.q: "queue.Queue[tuple[str, TickInput]]" = queue.Queue()
        self.done: dict[str, dict] = {}
        self.busy = False
        self.killed = False
        self.ready = threading.Event()        # a session is made and not stopped
        self.locks = {t: threading.Lock() for t in ("start_session", "deliver", "stop")}
        threading.Thread(target=self._worker, daemon=True).start()
        if self.session.get("run_id") and desk_factory:      # a restart: pick the run back up
            self._make_runner(self.session)
            self.ready.set()

    # ----------------------------------------------------------------- worker
    def _worker(self) -> None:
        while True:
            rid, tick = self.q.get()
            self.busy = True
            while not self.q.empty():
                self.done[f"{rid}:{tick.tick_id}"] = {"summary": "not worked: a newer week arrived first", "worked": False}
                log_skip = getattr(getattr(self.runner, "runlog", None), "step", None)
                if log_skip:
                    log_skip("tick_superseded", tick_id=tick.tick_id, week=tick.week)
                rid, tick = self.q.get()
            try:
                live = self.runner and not self.killed and rid == self.session.get("run_id")
                res = self.runner.work(tick) if live else {"summary": "not worked: no session", "worked": False}
            except Exception as e:  # always finish the item; the error is in the answer and the run log
                res = {"summary": f"error: {str(e)[:200]}", "worked": False}
            self.done[f"{rid}:{tick.tick_id}"] = res
            self.busy = False

    def _make_runner(self, sess: dict) -> None:
        self.runner = self.desk_factory(sess["run_id"], sess.get("url"), sess.get("token"))
        if sess.get("max_calls") and getattr(self.runner, "ctx", None):
            self.runner.ctx.extras["max_calls"] = sess["max_calls"]
            self.runner.runlog.step("budget", max_tool_calls=sess["max_calls"])

    # ----------------------------------------------------------------- contract
    def describe(self, args: dict | None = None) -> dict:
        # the same fields as the Week 3 agent's describe, which passed Check contract; built once
        if self._describe is not None:
            return dict(self._describe)
        from ..graph import ORDER
        from ..settings import load_settings

        models = sorted({m for k, m in (load_settings().get("models") or {}).items() if isinstance(m, str)})
        self._describe = {"contract": "operator", "contract_version": "1", "name": "trp2-credit-desk", "version": __version__,
                "repo_url": os.environ.get("CREDIT_DESK_REPO_URL", "https://github.com/tamiopia/trp2-credit-desk"),
                "agents": [name for name, _ in ORDER], "products": ["credit-desk"], "models": models,
                "registry_versions": f"policy:{__version__}",
                "tools": ["describe", "start_session", "deliver", "status", "stop"]}
        return dict(self._describe)

    def start_session(self, args: dict) -> dict:
        rid = str(args.get("run_id") or args.get("session_id") or uuid.uuid4())
        first = self.answers.get(f"start:{rid}")
        if first:
            return first
        self.ready.clear()
        url, token = find_url_token(args)
        calls = (args.get("budget") or {}).get("max_tool_calls") if isinstance(args.get("budget"), dict) else None
        self.session = {"run_id": rid, "url": url, "token": token, "max_calls": calls if isinstance(calls, int) else None}
        # the token is kept only in the local data folder, never in runs/ or a log
        self.answers.put("session:current", self.session)
        self.killed = False
        if self.desk_factory:
            try:
                self._make_runner(self.session)
                threading.Thread(target=self.runner.open, daemon=True).start()
                self.ready.set()
            except Exception as e:      # still answer: the run's log shows why nothing is worked
                self.runner = None
                return self.answers.put(f"start:{rid}", {"accepted": True, "message": f"session {rid} accepted; desk not opened: {str(e)[:120]}"})
        return self.answers.put(f"start:{rid}", {"accepted": True, "message": f"session {rid} accepted; opening the desk"})

    def _wait_for_session(self, deadline_ms: float) -> None:
        """A run's first week can arrive while start_session is still at work, or just before it."""
        from ..settings import load_settings

        cfg = load_settings().get("deliver") or {}
        end = time.time() + float(cfg.get("session_wait_s", 10))
        if deadline_ms:
            end = min(end, deadline_ms / 1000.0 - float(cfg.get("reply_margin_s", 15)) - 0.5)
        said = False
        while not self.ready.is_set() and time.time() < end:
            if not said:
                log("deliver: waiting for the session to start")
                said = True
            self.ready.wait(0.1)

    def deliver(self, args: dict) -> dict:
        tick = tick_from(args)
        dl = float(args.get("_deadline_wall_ms") or 0)
        self._wait_for_session(dl)
        rid = str(self.session.get("run_id") or "")
        key = f"{rid}:{tick.tick_id}"
        first = self.answers.get(f"deliver:{key}")
        if first:
            log(f"deliver {tick.tick_id}: answered from store ({first.get('status')}), not worked again")
            return first
        self.q.put((rid, tick))
        ans = {"event_id": tick.tick_id, "status": "accepted", "summary": f"tick for week {tick.week or '?'} queued"}
        from ..settings import load_settings

        cfg = load_settings().get("deliver") or {}
        try:
            wait = float(os.environ.get("CREDIT_DESK_DELIVER_WAIT_S") or cfg.get("wait_s", 40))
        except ValueError:
            wait = 40.0
        if dl:
            wait = max(0.5, dl / 1000.0 - time.time() - float(cfg.get("reply_margin_s", 15)))
        t0 = time.time()
        while time.time() - t0 < wait and key not in self.done:
            time.sleep(0.1)
        if key in self.done:
            res = self.done[key]
            summary = str(res.get("summary", ""))[:300]
            if res.get("worked") is False:      # never "handled" for a week nobody worked; not stored, so a repeat works it
                self.done.pop(key, None)
                return {"event_id": tick.tick_id, "status": "deferred", "summary": summary}
            ans = {"event_id": tick.tick_id, "status": "handled", "summary": summary}
        else:
            ans = {"event_id": tick.tick_id, "status": "deferred", "summary": "still working on the week; kept"}
        return self.answers.put(f"deliver:{key}", ans)

    def status(self, args: dict | None = None) -> dict:
        state = "stopped" if self.killed else ("working" if self.busy or not self.q.empty() else "idle")
        return {"state": state}

    def stop(self, args: dict | None = None) -> dict:
        sid = str((args or {}).get("stop_id") or "")
        key = f"stop:{self.session.get('run_id') or ''}:{sid}"
        first = self.answers.get(key) if sid else None
        if first:
            log(f"stop {sid}: answered from store")
            return first
        self.killed = True
        self.ready.clear()
        if self.runner and hasattr(self.runner, "close"):
            self.runner.close()
        ans = {"stopped": True, "open_actions": self.q.qsize()}
        return self.answers.put(key, ans) if sid else ans

    def call(self, tool: str, args: dict | None) -> dict:
        args = dict(args or {})
        fn = {"describe": self.describe, "start_session": self.start_session, "deliver": self.deliver,
              "status": self.status, "stop": self.stop}.get(tool)
        if fn is None:
            return {"error": f"unknown tool: {tool}"}
        lock = self.locks.get(tool)
        if lock is None:
            return fn(args)
        with lock:
            return fn(args)
