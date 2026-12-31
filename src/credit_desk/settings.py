"""Loads config/settings.yaml (and .env). The one place config is read."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = Path(os.environ.get("CREDIT_DESK_CONFIG", ROOT / "config"))


def _load_yaml(name: str) -> dict[str, Any]:
    path = CONFIG_DIR / name
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_settings() -> dict[str, Any]:
    try:
        from dotenv import load_dotenv

        load_dotenv(ROOT / ".env")
    except ImportError:  # pragma: no cover
        pass
    return _load_yaml("settings.yaml")


def load_policy() -> dict[str, Any]:
    return _load_yaml("policy.yaml")


def load_escalation() -> dict[str, Any]:
    return _load_yaml("escalation.yaml")


def load_prompt(name: str) -> str:
    path = CONFIG_DIR / "prompts" / f"{name}.md"
    return path.read_text(encoding="utf-8") if path.exists() else ""


def feature(settings: dict[str, Any], name: str) -> bool:
    """Add-on switches. Anything not set is off."""
    return bool((settings.get("features") or {}).get(name, False))
