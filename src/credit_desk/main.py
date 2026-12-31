"""Entry point: `credit-desk` or `python -m credit_desk.main`.

  credit-desk --ticks replay/cases/empty-tick.json   run saved ticks offline (no world calls)
  credit-desk --graph                                print the graph

TODO: the live loop over Sim Hours (tools.SimHoursTools) once its tools are wired.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .graph import build_graph, make_context, run_tick
from .llm import LLMClient
from .schemas import TickInput
from .tracing import summarize_costs


def load_ticks(path: str | Path) -> list[TickInput]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return [TickInput(**t) for t in (data["ticks"] if isinstance(data, dict) else data)]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="credit-desk")
    ap.add_argument("--ticks", help="JSON file with saved ticks to run")
    ap.add_argument("--graph", action="store_true", help="print the graph as Mermaid")
    ap.add_argument("--no-model", action="store_true", help="run without a model client")
    args = ap.parse_args(argv)

    ctx = make_context(llm=None)
    if not args.no_model:
        ctx.llm = LLMClient(ctx.settings)
    app = build_graph(ctx)
    if args.graph:
        print(app.get_graph().draw_mermaid())
        return 0
    if not args.ticks:
        ap.print_help()
        return 1
    ledger, costs = [], []
    for tick in load_ticks(args.ticks):
        out = run_tick(app, tick, ledger)
        ledger = out.get("ledger", [])
        costs += out.get("costs", [])
        print(json.dumps({"tick": tick.tick_id,
                          "scheduled": [a.model_dump() for a in out.get("scheduled", [])],
                          "escalations": [e.model_dump() for e in out.get("escalations", [])],
                          "errors": out.get("errors", [])}, ensure_ascii=False))
    print(json.dumps({"cost": summarize_costs(costs)}))
    ctx.tracer.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
