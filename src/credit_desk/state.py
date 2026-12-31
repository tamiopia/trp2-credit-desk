"""Shared state that flows through the graph, and the context every node gets.

Each part reads what earlier parts wrote and returns only its own keys.
"""
from __future__ import annotations

import operator
from dataclasses import dataclass, field
from typing import Annotated, Any, TypedDict

from langgraph.store.base import BaseStore

from .schemas import (
    Allocation,
    CallCost,
    ChainStep,
    Discrepancy,
    Escalation,
    Fact,
    GuardVerdict,
    Judgment,
    LedgerEntry,
    NoteReading,
    OverrideRecord,
    RawEvent,
    ScheduledAction,
    TickInput,
    ZombieFlag,
)


class DeskState(TypedDict, total=False):
    tick: TickInput
    ledger: list[LedgerEntry]           # intake: every event seen, with duplicates marked
    events: list[RawEvent]              # intake: new events for this tick
    facts: list[Fact]                   # facts
    notes: list[NoteReading]            # facts (notes reader)
    discrepancies: list[Discrepancy]    # reconciler
    chain_steps: list[ChainStep]        # chains
    zombies: list[ZombieFlag]           # zombie
    judgments: list[Judgment]           # judge
    allocations: list[Allocation]       # allocator
    verdicts: list[GuardVerdict]        # guard
    escalations: list[Escalation]       # escalation
    overrides: list[OverrideRecord]     # escalation add-on (override log), empty when off
    scheduled: list[ScheduledAction]    # scheduler
    costs: Annotated[list[CallCost], operator.add]   # any part that calls a model
    errors: Annotated[list[str], operator.add]       # any part


@dataclass
class DeskContext:
    """What every node gets besides the state. Built once in graph.py."""

    settings: dict[str, Any]
    policy: dict[str, Any]
    escalation: dict[str, Any]
    store: BaseStore
    llm: Any = None          # llm.client.LLMClient, or a fake in tests
    tools: Any = None        # tools.node.SimHoursTools
    tracer: Any = None       # tracing.node.Tracer
    extras: dict[str, Any] = field(default_factory=dict)
