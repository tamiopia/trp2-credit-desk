"""Sim Hours tool calls: the only place the desk talks to the world.

STUB: the Week 4 world's tool list is not wired yet. TODO: read ticks and send actions through
the Sim Hours API (base URL and token from the env vars named in settings.yaml).
FakeTools is for tests and the replay bench.
"""
from __future__ import annotations

import os
from typing import Any

from ..schemas import ScheduledAction, TickInput


class SimHoursTools:
    def __init__(self, settings: dict[str, Any] | None = None):
        cfg = (settings or {}).get("sim_hours", {})
        self.base_url = os.environ.get(cfg.get("base_url_env", "SIM_HOURS_BASE_URL"), "")
        self.token = os.environ.get(cfg.get("token_env", "SIM_HOURS_TOKEN"), "")

    def next_tick(self) -> TickInput | None:
        raise NotImplementedError("TODO: read the next tick from Sim Hours")

    def send(self, action: ScheduledAction) -> dict[str, Any]:
        raise NotImplementedError("TODO: send one action to Sim Hours")


class FakeTools:
    """Plays back a list of ticks and records what was sent."""

    def __init__(self, ticks: list[TickInput] | None = None):
        self._ticks = list(ticks or [])
        self.sent: list[ScheduledAction] = []

    def next_tick(self) -> TickInput | None:
        return self._ticks.pop(0) if self._ticks else None

    def send(self, action: ScheduledAction) -> dict[str, Any]:
        self.sent.append(action)
        return {"ok": True, "action_id": action.action_id}
