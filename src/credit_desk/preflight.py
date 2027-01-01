"""Checks before spending a Sim Hours run, and after the first one.

  credit-desk preflight                    env vars set, config loads, one tiny Groq call, relay answers
  credit-desk check-tools runs/<id>        the run's tools/list beside what the desk calls, and how
                                           each of the desk's arguments mapped onto the run's schema
Neither prints a secret.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from .tools.node import SYNONYMS, TOOLS, map_args

SAMPLE = {
    "open_desk": {}, "read_desk": {}, "read_file": {"borrower": "B01"}, "read_statement": {"borrower": "B01", "from_week": -11, "to_week": 0},
    "read_page": {"page": "handbook"}, "set_limit": {"borrower": "B01", "limit": 5400, "reason": "r", "idempotency_key": "k"},
    "ask_security": {"borrower": "B01", "reason": "r", "idempotency_key": "k"}, "send_officer": {"borrower": "B01", "idempotency_key": "k"},
    "file_outlook": {"chances": {"B01": 12.0, "B02": 40.0}, "idempotency_key": "k"},
}


def check_tools(schemas: dict[str, dict]) -> list[str]:
    lines, problems = [], 0
    for logical, name in TOOLS.items():
        if name not in schemas:
            lines.append(f"MISSING  {name}: the run has no such tool")
            problems += 1
            continue
        props = (schemas[name] or {}).get("properties") or {}
        required = set((schemas[name] or {}).get("required") or [])
        got = map_args(schemas[name], SAMPLE[logical])
        unfilled = sorted(required - set(got))
        flag = "FIX     " if unfilled else "ok      "
        problems += bool(unfilled)
        lines.append(f"{flag} {name}: sends {json.dumps(got)}" + (f"; required but not filled: {unfilled}" if unfilled else ""))
        extra = sorted(set(props) - set(got))
        if extra:
            lines.append(f"         optional fields not sent: {extra}")
    others = sorted(set(schemas) - set(TOOLS.values()))
    if others:
        lines.append(f"other tools the run offers (unused): {others}")
    lines.append(f"{problems} problem(s). Fix SYNONYMS or shape_value in src/credit_desk/tools/node.py, add a test, rerun."
                 if problems else "every desk tool maps onto the run's schema")
    return lines


def preflight() -> list[str]:
    from .settings import load_escalation, load_policy, load_settings

    s = load_settings()
    out = []
    for k in ("GROQ_API_KEY", "SIMHOURS_RELAY_MCP_URL", "SIMHOURS_RELAY_KEY"):
        out.append(f"{'ok  ' if os.environ.get(k) else 'MISSING'} {k} {'is set' if os.environ.get(k) else 'is not set'}")
    out.append(f"ok   config: {len(load_policy())} policy sections, {len(load_escalation())} escalation triggers")
    if os.environ.get("GROQ_API_KEY"):
        from .llm import LLMClient

        try:
            r = LLMClient(s).complete_json(s["models"]["judge"], "Answer with the JSON asked for.", {"say": "ok"},
                                           {"type": "object", "additionalProperties": False, "required": ["ok"],
                                            "properties": {"ok": {"type": "boolean"}}}, name="ping")
            out.append(f"ok   model {r.model} answered via {r.via} ({r.tokens_in}+{r.tokens_out} tokens, {r.cost_usd} USD)")
        except Exception as e:
            out.append(f"FAIL model call: {str(e)[:200]}")
    if os.environ.get("SIMHOURS_RELAY_MCP_URL") and os.environ.get("SIMHOURS_RELAY_KEY"):
        from .tools.mcp import McpClient

        try:
            names = [t.get("name") for t in McpClient(os.environ["SIMHOURS_RELAY_MCP_URL"], os.environ["SIMHOURS_RELAY_KEY"]).list_tools_full()]
            ok = all(n in names for n in ("endpoint_inbox_next", "endpoint_reply"))
            out.append(f"{'ok  ' if ok else 'FAIL'} relay answers; tools: {', '.join(sorted(n for n in names if n))}")
        except Exception as e:
            out.append(f"FAIL relay: {str(e)[:200]}")
    return out


def load_tools_list(path: str) -> dict[str, dict]:
    p = Path(path)
    if p.is_dir():
        p = p / "tools-list.json"
    return json.loads(p.read_text(encoding="utf-8"))


__all__ = ["check_tools", "preflight", "load_tools_list", "SYNONYMS"]
