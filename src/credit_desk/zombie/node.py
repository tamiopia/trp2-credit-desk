"""Zombie detector.

Flags subjects that look alive in the records but have had no real activity, with the record ids
that show it.

STUB: flags nothing. TODO: write the signals from the Week 4 brief.
"""
from __future__ import annotations

from ..state import DeskContext, DeskState


def node(state: DeskState, ctx: DeskContext) -> dict:
    return {"zombies": []}
