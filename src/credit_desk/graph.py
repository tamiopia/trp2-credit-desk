"""LangGraph wiring. The only place the parts meet.

Order per tick:
  intake -> facts -> reconciler -> chains -> zombie -> judge -> allocator -> guard
         -> escalation -> scheduler -> memory -> END

Every node has the same shape, node(state, ctx) -> dict of its own keys. Each one runs inside a
tracing span, and any model cost it returns is logged to Langfuse (when tracing is on).
"""
from __future__ import annotations

from typing import Any, Callable

from langgraph.graph import END, START, StateGraph
from langgraph.store.base import BaseStore
from langgraph.store.memory import InMemoryStore

from . import allocator, chains, escalation, facts, guard, intake, judge, memory, reconciler, scheduler, zombie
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
    ("allocator", allocator.node),
    ("guard", guard.node),
    ("escalation", escalation.node),
    ("scheduler", scheduler.node),
    ("memory", memory.node),
]


def make_context(settings: dict[str, Any] | None = None, *, store: BaseStore | None = None,
                 llm: Any = None, tools: Any = None, tracer: Any = None) -> DeskContext:
    settings = load_settings() if settings is None else settings
    return DeskContext(settings=settings, policy=load_policy(), escalation=load_escalation(),
                       store=store or InMemoryStore(), llm=llm, tools=tools,
                       tracer=tracer or Tracer(settings))


def _wrap(name: str, fn: Callable[[DeskState, DeskContext], dict], ctx: DeskContext):
    def run(state: DeskState) -> dict:
        with ctx.tracer.span(name):
            out = fn(state, ctx)
        if out.get("costs"):
            ctx.tracer.log_costs(out["costs"])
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
    """Run one tick. Pass the previous tick's ledger to keep one running ledger."""
    return app.invoke({"tick": tick, "ledger": list(ledger or []), "costs": [], "errors": []})
