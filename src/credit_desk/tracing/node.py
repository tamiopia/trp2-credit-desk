"""Tracing: one Langfuse trace per tick, one span per part, and cost per model call.

Langfuse runs only when its keys are set (see .env.example). Without them every call here is a
no-op, so tests and offline runs need no account.
"""
from __future__ import annotations

import contextlib
import os
from typing import Any, Iterator

from ..schemas import CallCost


class Tracer:
    def __init__(self, settings: dict[str, Any] | None = None):
        cfg = (settings or {}).get("tracing", {})
        pk = os.environ.get(cfg.get("public_key_env", "LANGFUSE_PUBLIC_KEY"))
        sk = os.environ.get(cfg.get("secret_key_env", "LANGFUSE_SECRET_KEY"))
        host = os.environ.get(cfg.get("host_env", "LANGFUSE_HOST")) or None
        self._lf = None
        if cfg.get("enabled", True) and pk and sk:
            from langfuse import Langfuse

            self._lf = Langfuse(public_key=pk, secret_key=sk, host=host)

    @property
    def enabled(self) -> bool:
        return self._lf is not None

    @contextlib.contextmanager
    def span(self, name: str, input: Any = None) -> Iterator[Any]:
        if self._lf is None:
            yield None
            return
        with self._lf.start_as_current_span(name=name, input=input) as s:
            yield s

    def log_costs(self, costs: list[CallCost]) -> None:
        if self._lf is None:
            return
        for c in costs:
            with self._lf.start_as_current_generation(
                name=c.part, model=c.model,
                usage_details={"input": c.tokens_in, "output": c.tokens_out},
                cost_details={"total": c.cost_usd},
            ):
                pass

    def flush(self) -> None:
        if self._lf is not None:
            self._lf.flush()


def summarize_costs(costs: list[CallCost]) -> dict[str, Any]:
    by_part: dict[str, float] = {}
    for c in costs:
        by_part[c.part] = round(by_part.get(c.part, 0.0) + c.cost_usd, 6)
    return {"calls": len(costs), "total_usd": round(sum(by_part.values()), 6), "by_part": by_part}
