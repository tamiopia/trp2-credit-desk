"""Shared fixtures. No test needs a network, a model key or a Langfuse account."""
from __future__ import annotations

import copy
import os
from typing import Any

import pytest
from langgraph.store.memory import InMemoryStore

from credit_desk.graph import make_context
from credit_desk.llm import LLMResult
from credit_desk.schemas import BorrowerRow, DeskSnapshot, Judgment, RawEvent, TickInput
from credit_desk.settings import load_settings


# Set but empty, so loading .env doesn't fill them in: no test sends traces to a real Langfuse.
os.environ["LANGFUSE_PUBLIC_KEY"] = os.environ["LANGFUSE_SECRET_KEY"] = ""


class FakeLLM:
    """Answers from a function of the case (or a list), and records every call."""

    def __init__(self, answers: list[dict[str, Any]] | None = None, fn=None):
        self.answers = list(answers or [])
        self.fn = fn
        self.calls: list[dict[str, Any]] = []

    def complete_json(self, model, system, user, schema, name="answer"):
        self.calls.append({"model": model, "user": user, "schema": schema, "name": name})
        if self.fn:
            data = self.fn(user)
        else:
            data = self.answers.pop(0) if self.answers else {}
        return LLMResult(data=data, model=model, tokens_in=100, tokens_out=20, cost_usd=0.0001)


@pytest.fixture
def settings():
    s = copy.deepcopy(load_settings())
    s["features"] = {"override_log": False, "borrower_explanation": False, "trace_reviewer": False}
    return s


@pytest.fixture
def ctx(settings):
    return make_context(settings, store=InMemoryStore(), llm=None)


@pytest.fixture
def fake_llm():
    return FakeLLM


def ev(event_id, kind="record", subject_id="S1", **payload):
    return RawEvent(event_id=event_id, kind=kind, subject_id=subject_id, payload=payload)


def tick(tick_id="t1", week=1, *events, final=False):
    return TickInput(tick_id=tick_id, week=week, final=final, events=list(events))


def desk(*rows, funds=100000.0, capital=None, week=1):
    return DeskSnapshot(week=week, funds=funds, capital=capital, record_id=f"desk:w{week}",
                        borrowers=[BorrowerRow(borrower_id=b, limit=l, drawn=d) for b, l, d in rows])


def judgment(bid, limit, outlook=10.0, conf=0.8, decision="hold", **kw):
    return Judgment(judgment_id=f"w1:{bid}", subject_id=bid, decision=decision, proposed_limit=limit,
                    outlook_pct=outlook, confidence=conf, **kw)
