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
    ChainLink,
    DeskSnapshot,
    Discrepancy,
    Escalation,
    Fact,
    GuardVerdict,
    Group,
    Judgment,
    LedgerEntry,
    NoteReading,
    OverrideRecord,
    RawEvent,
    ScheduledAction,
    Signals,
    TickInput,
    ZombieFlag,
)


class DeskState(TypedDict, total=False):
    tick: TickInput
    skip: bool                          # intake: this week was already worked; every later part does nothing
    week: int                           # intake/facts: the desk week this tick works
    ledger: list[LedgerEntry]           # intake
    events: list[RawEvent]              # intake: new events for this tick (add-on inputs)
    desk: DeskSnapshot                  # facts (reader)
    records: dict[str, dict[str, Any]]  # facts (reader): raw records by borrower id (file, statement, visit)
    pages: dict[str, Any]               # facts (reader): handbook, closed-files, market
    facts: list[Fact]                   # facts
    notes: list[NoteReading]            # facts (notes reader)
    signals: list[Signals]              # facts
    discrepancies: list[Discrepancy]    # reconciler
    links: list[ChainLink]              # chains
    groups: list[Group]                 # chains
    zombies: list[ZombieFlag]           # zombie
    judgments: list[Judgment]           # judge; visits (those just visited, judged again)
    visited: list[ScheduledAction]      # visits: the officer's visits of this week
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
    tools: Any = None        # tools.node.DeskTools or FakeDesk
    tracer: Any = None       # tracing.node.Tracer
    runlog: Any = None       # tracing.runlog.RunLog: files under runs/<run_id>/
    extras: dict[str, Any] = field(default_factory=dict)
