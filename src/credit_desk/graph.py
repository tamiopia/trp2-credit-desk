"""LangGraph wiring. The only place the parts meet.

Order per weekly tick:
  intake -> facts -> reconciler -> chains -> zombie -> judge -> visits -> allocator -> guard
         -> escalation -> scheduler -> memory -> END

Every node has the same shape, node(state, ctx) -> dict of its own keys. A repeat tick is marked
by intake and every later node does nothing. Each node runs inside a tracing span; any model cost
it returns goes to Langfuse (when on) and to the run's cost.jsonl.
"""
from __future__ import annotations

from typing import Any, Callable

from langgraph.graph import END, START, StateGraph
from langgraph.store.base import BaseStore
from langgraph.store.memory import InMemoryStore

from . import allocator, chains, escalation, facts, guard, intake, judge, memory, reconciler, scheduler, visits, zombie
from .settings import load_escalation, load_policy, load_settings
from .state import DeskContext, DeskState
from .tracing import Tracer

ORDER: list[tuple[str, Callable[[DeskState, DeskContext], dict]]] = [
    ("intake", intake.node),
    ("facts", facts.node),
    ("reconciler", reconciler.node),
    ("chains", chains.node),
    ("zombie", zombie.node),
    ("judge", judge.node),
    ("visits", visits.node),
    ("allocator", allocator.node),
    ("guard", guard.node),
    ("escalation", escalation.node),
    ("scheduler", scheduler.node),
    ("memory", memory.node),
]


def make_context(settings: dict[str, Any] | None = None, *, store: BaseStore | None = None, llm: Any = None,
                 tools: Any = None, tracer: Any = None, runlog: Any = None) -> DeskContext:
    settings = load_settings() if settings is None else settings
    return DeskContext(settings=settings, policy=load_policy(), escalation=load_escalation(),
                       store=store or InMemoryStore(), llm=llm, tools=tools, tracer=tracer or Tracer(settings),
                       runlog=runlog)


def _wrap(name: str, fn: Callable[[DeskState, DeskContext], dict], ctx: DeskContext):
    def run(state: DeskState) -> dict:
        with ctx.tracer.span(name):
            out = fn(state, ctx)
        if out.get("costs"):
            ctx.tracer.log_costs(out["costs"])
            if ctx.runlog:
                for c in out["costs"]:
                    ctx.runlog.append("cost.jsonl", {"week": state.get("week"), **c.model_dump()})
        if ctx.runlog and out.get("errors"):
            ctx.runlog.step(name, errors=out["errors"])
        return out

    run.__name__ = f"{name}_node"
    return run


def build_graph(ctx: DeskContext, checkpointer: Any = None):
    g = StateGraph(DeskState)
    prev = START
    for name, fn in ORDER:
        g.add_node(name, _wrap(name, fn, ctx))
        g.add_edge(prev, name)
        prev = name
    g.add_edge(prev, END)
    return g.compile(checkpointer=checkpointer)


def run_tick(app, tick, ledger=None) -> DeskState:
    return app.invoke({"tick": tick, "ledger": list(ledger or []), "costs": [], "errors": []})
