"""Run files: everything a run decided, under runs/<run_id>/. Nothing is cut short.

  steps.jsonl      every step and every tool call, with its arguments and answer
  guard.jsonl      one line per move the guard corrected or stopped
  cost.jsonl       one line per model call: part, model, tokens, USD
  week-NN/*.json   what each part decided that week (raw records under week-NN/raw/)
"""
from __future__ import annotations

import json
import re
import threading
import time
from pathlib import Path
from typing import Any

SECRET = re.compile(r"token(?!s_(in|out)$)|secret|password|api_key|authorization", re.I)


def redact(obj: Any, depth: int = 0) -> Any:
    if depth > 8:
        return obj
    if isinstance(obj, dict):
        return {k: ("<redacted>" if SECRET.search(str(k)) else redact(v, depth + 1)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [redact(v, depth + 1) for v in obj]
    return obj


def failures(step: dict) -> list[tuple[str, str]]:
    """What went wrong in one step, as (part or tool, error). A failed call says which fields it sent
    (names only). tick_done only repeats the parts' errors."""
    if step.get("node") == "tick_done":
        return []
    found = [str(e) for e in step.get("errors") or []] + ([str(step["error"])] if step.get("error") else [])
    if "args" in step:
        found = [f"sent ({', '.join(step['args'])}): {e}" for e in found]
    return [(str(step.get("tool") or step["node"]), e) for e in found]


class RunLog:
    def __init__(self, root: str | Path, run_id: str):
        self.run_id = run_id
        self.dir = Path(root) / re.sub(r"[^A-Za-z0-9._-]", "_", run_id)[:120]
        self.dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self.failed: list[tuple[str, str]] | None = None   # a list only when the trace reviewer add-on is on

    def _dump(self, obj: Any) -> str:
        return json.dumps(redact(obj), ensure_ascii=False, default=lambda o: o.model_dump() if hasattr(o, "model_dump") else str(o))

    def append(self, name: str, obj: dict) -> None:
        with self._lock, (self.dir / name).open("a", encoding="utf-8") as f:
            f.write(self._dump(obj) + "\n")

    def step(self, node: str, **kw: Any) -> None:
        step = {"t": round(time.time(), 3), "node": node, **kw}
        self.append("steps.jsonl", step)
        if self.failed is not None:
            self.failed += failures(step)

    def write_json(self, name: str, obj: Any) -> None:
        p = self.dir / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(self._dump(obj), encoding="utf-8")

    def write_week(self, week: int | None, name: str, obj: Any) -> None:
        self.write_json(f"week-{int(week or 0):02d}/{name}", obj)
