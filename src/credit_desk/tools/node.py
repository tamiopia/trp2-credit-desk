"""Desk tools: the only place the desk talks to the run.

The run's tool names are the brief's (credit_open_desk, credit_read_desk, ...). Argument names are
NOT guessed: on connect the desk reads tools/list and fills each call from the tool's own input
schema, matching our logical names (borrower, limit, reason, page, chances) to its properties.
Every call, its arguments and its answer go to the run log. A 401 stops the desk at once.
"""
from __future__ import annotations

import time
from typing import Any

from .mcp import McpClient, McpError, Unauthorized

TOOLS = {
    "open_desk": "credit_open_desk",
    "read_desk": "credit_read_desk",
    "read_file": "credit_read_file",
    "read_statement": "credit_read_statement",
    "read_page": "credit_read_page",
    "set_limit": "credit_set_limit",
    "ask_security": "credit_ask_security",
    "send_officer": "credit_send_officer",
    "file_outlook": "credit_file_outlook",
}
# Answers that won't change however often the same call is sent.
FINAL_CODES = {"invalid_args", "unknown_tool", "not_found", "run_ended"}
WRITES = {"set_limit", "ask_security", "send_officer", "file_outlook", "open_desk"}

# Our logical argument -> words a tool's property may use for it, best first.
SYNONYMS: dict[str, list[str]] = {
    "borrower": ["borrower", "borrower_id", "id", "customer", "customer_id", "account", "account_id"],
    "limit": ["limit", "new_limit", "amount", "value", "limit_k"],
    "reason": ["reason", "note", "why", "rationale", "comment"],
    "page": ["page", "page_id", "name", "id", "doc"],
    "from_week": ["from_week", "start_week", "first_week", "from", "since"],
    "to_week": ["to_week", "end_week", "last_week", "to", "until"],
    "chances": ["chances", "outlooks", "outlook", "probabilities", "forecasts", "items", "entries"],
    "idempotency_key": ["idempotency_key", "request_id", "key"],
}


class Refused(McpError):
    """The call reached the tool and the tool said no: sending it again won't change that."""


def unwrap(name: str, out: Any) -> Any:
    """The run answers {ok, data: {status, response}, error}: give the parts the response itself. A call
    that got through but was refused (status "error") is an error here too, so no part counts it as done."""
    data = out.get("data") if isinstance(out, dict) else None
    if not isinstance(data, dict) or "response" not in data:
        return out
    resp = data["response"]
    if data.get("status") == "error":
        code = resp.get("error") if isinstance(resp, dict) else resp
        raise Refused(f"{name}: refused: {code}", code=str(code or "refused"))
    return resp


def _norm(s: str) -> str:
    return s.lower().replace("-", "_")


def map_args(schema: dict | None, logical: dict[str, Any]) -> dict[str, Any]:
    """Fill a tool's arguments from its input schema. Unknown schema: the logical names as they are."""
    props = (schema or {}).get("properties") or {}
    if not props:
        return {k: v for k, v in logical.items() if k != "idempotency_key"}
    out: dict[str, Any] = {}
    used: set[str] = set()
    for key, value in logical.items():
        target = None
        for cand in SYNONYMS.get(key, [key]):
            target = next((p for p in props if _norm(p) == cand and p not in used), None)
            if target:
                break
        if target is None:
            target = next((p for p in props if key in _norm(p) and p not in used), None)
        if target is None:
            continue            # the tool has no such field (e.g. no idempotency key): leave it out
        used.add(target)
        out[target] = shape_value(props[target], value)
    return out


def shape_value(prop: dict, value: Any) -> Any:
    """Outlooks come as {borrower: pct}. Give them in the shape the property asks for."""
    if not isinstance(value, dict):
        if prop.get("type") == "integer" and isinstance(value, (int, float)):
            value = int(round(value))
        if isinstance(value, (int, float)) and not isinstance(value, bool):     # keep to the tool's own range
            value = max(value, prop["minimum"]) if "minimum" in prop else value
            value = min(value, prop["maximum"]) if "maximum" in prop else value
        return value
    if prop.get("type") == "array":
        item = (prop.get("items") or {}).get("properties") or {}
        id_key = next((k for k in item if _norm(k) in SYNONYMS["borrower"]), "borrower")
        val_key = next((k for k in item if k != id_key), "chance")
        as_int = (item.get(val_key) or {}).get("type") == "integer"
        return [{id_key: b, val_key: int(round(p)) if as_int else p} for b, p in value.items()]
    each = prop.get("additionalProperties")
    if isinstance(each, dict):              # {borrower: pct}, each value in the shape the tool asks for
        return {b: shape_value(each, p) for b, p in value.items()}
    return value


class DeskTools:
    def __init__(self, url: str, token: str | None, runlog: Any = None, timeout: float = 30.0):
        self.client = McpClient(url, token, timeout=timeout, keep_alive=True, max_idle=8)
        self.runlog = runlog
        self.schemas: dict[str, dict] = {}
        self.about: dict[str, str] = {}         # what each tool says about itself, where a run may state its limits
        self.stopped = False

    def discover(self) -> dict[str, dict]:
        try:
            for t in self.client.list_tools_full():
                self.schemas[t.get("name", "")] = t.get("inputSchema") or t.get("input_schema") or {}
                self.about[t.get("name", "")] = str(t.get("description") or "")
        except Unauthorized:
            self.stopped = True
            raise
        except McpError as e:
            self._log("tools_list_failed", error=str(e))
        if self.runlog:
            self.runlog.write_json("tools-list.json", self.schemas)
            self.runlog.write_json("tools-about.json", self.about)
        return self.schemas

    def says(self, logical: str) -> str:
        """The tool's description and those of its fields."""
        name = TOOLS[logical]
        props = (self.schemas.get(name) or {}).get("properties") or {}
        return ". ".join([self.about.get(name, ""), *(str(p.get("description") or "") for p in props.values() if isinstance(p, dict))])

    def _log(self, node: str, **kw: Any) -> None:
        if self.runlog:
            self.runlog.step(node, **kw)

    def call(self, logical: str, retries: int = 2, **kwargs: Any) -> Any:
        if self.stopped:
            raise Unauthorized("the run is over; not calling")
        name = TOOLS[logical]
        args = map_args(self.schemas.get(name), kwargs)
        last: Exception | None = None
        # reads retry on a network error; writes retry only when the tool takes an idempotency key
        tries = 1 + retries if (logical not in WRITES or "idempotency_key" in kwargs and
                                any(_norm(p) in SYNONYMS["idempotency_key"] for p in (self.schemas.get(name) or {}).get("properties", {}))) else 1
        for i in range(tries):
            t0 = time.time()
            try:
                out = self.client.call(name, args, resend=logical not in WRITES)
                answer = unwrap(name, out)
                self._log("tool", tool=name, args=args, ok=True, ms=int((time.time() - t0) * 1000), result=out)
                return answer
            except Unauthorized as e:
                self.stopped = True
                self._log("tool", tool=name, args=args, ok=False, error=str(e))
                raise
            except McpError as e:
                last = e
                self._log("tool", tool=name, args=args, ok=False, error=str(e), attempt=i + 1)
                if e.code == "run_ended":           # like a 401: the run is over, nothing more is sent
                    self.stopped = True
                    raise Unauthorized("the run has ended") from e
                if e.code in FINAL_CODES or isinstance(e, Refused):
                    raise
                time.sleep(0.5 * (2 ** i))
        raise McpError(str(last))
