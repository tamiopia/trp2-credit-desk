"""Chain engine.

Tracks multi-step processes per subject (each step waits on the steps before it) and says which
steps are ready, done or broken this tick.

STUB: returns no steps. TODO: define the chains from the Week 4 brief.
"""
from __future__ import annotations

from ..state import DeskContext, DeskState


def node(state: DeskState, ctx: DeskContext) -> dict:
    return {"chain_steps": []}
