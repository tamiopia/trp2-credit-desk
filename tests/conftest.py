"""Shared fixtures. No test needs a network, a model key or a Langfuse account."""
from __future__ import annotations

import copy
from typing import Any

import pytest
from langgraph.store.memory import InMemoryStore

from credit_desk.graph import make_context
from credit_desk.llm import LLMResult
from credit_desk.schemas import RawEvent, TickInput
from credit_desk.settings import load_settings


class FakeLLM:
    """Returns canned answers in order and records every call."""

    def __init__(self, answers: list[dict[str, Any]] | None = None):
        self.answers = list(answers or [])
        self.calls: list[dict[str, Any]] = []

    def complete_json(self, model, system, user, schema, name="answer"):
        self.calls.append({"model": model, "user": user, "schema": schema, "name": name})
        data = self.answers.pop(0) if self.answers else {}
        return LLMResult(data=data, model=model, tokens_in=100, tokens_out=20, cost_usd=0.0001)


@pytest.fixture
def settings():
    s = copy.deepcopy(load_settings())
    s.setdefault("features", {})
    s["features"]["override_log"] = False
    s["features"]["borrower_explanation"] = False
    return s


@pytest.fixture
def ctx(settings):
    return make_context(settings, store=InMemoryStore(), llm=None)


@pytest.fixture
def fake_llm():
    return FakeLLM


def ev(event_id, kind="record", subject_id="S1", **payload):
    return RawEvent(event_id=event_id, kind=kind, subject_id=subject_id, payload=payload)


def tick(tick_id="t1", *events):
    return TickInput(tick_id=tick_id, events=list(events))
