"""A small MCP client (JSON-RPC over streamable HTTP). Same shape as the Week 3 client that ran
every graded Week 3 run. A 401 means the run is over: it raises Unauthorized and is never retried.
"""
from __future__ import annotations

import itertools
import json
import urllib.error
import urllib.request
from typing import Any


class McpError(Exception):
    pass


class Unauthorized(McpError):
    """401: the token is over (run ended, expired or revoked). Never retry."""


class McpClient:
    def __init__(self, url: str, token: str | None = None, timeout: float = 30.0,
                 client_name: str = "trp2-credit-desk", headers: dict | None = None):
        self.url, self.token, self.timeout, self.name = url, token, timeout, client_name
        self.extra_headers = dict(headers or {})
        self.sid: str | None = None
        self.ids = itertools.count(1)
        self._init_done = False

    def _post(self, payload: dict, timeout: float | None = None) -> dict | None:
        data = json.dumps(payload).encode()
        headers = {"content-type": "application/json", "accept": "application/json, text/event-stream",
                   **self.extra_headers}
        if self.token:
            headers["authorization"] = f"Bearer {self.token}"
        if self.sid:
            headers["mcp-session-id"] = self.sid
        req = urllib.request.Request(self.url, data=data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout or self.timeout) as r:
                sid = r.headers.get("mcp-session-id")
                if sid:
                    self.sid = sid
                body = r.read().decode()
                ctype = r.headers.get("content-type", "")
        except urllib.error.HTTPError as e:
            if e.code == 401:
                raise Unauthorized("HTTP 401: the run's token is over; start a new run") from e
            raise McpError(f"HTTP {e.code}: {e.read().decode()[:200]}") from e
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            raise McpError(f"cannot reach the MCP server: {e}") from e
        if not body.strip():
            return None
        if "text/event-stream" in ctype:
            msgs = [json.loads(line[5:]) for line in body.splitlines() if line.startswith("data:") and line[5:].strip()]
            return msgs[-1] if msgs else None
        return json.loads(body)

    def initialize(self) -> None:
        if self._init_done:
            return
        self._post({"jsonrpc": "2.0", "id": next(self.ids), "method": "initialize",
                    "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                               "clientInfo": {"name": self.name, "version": "0.2.0"}}})
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})
        self._init_done = True

    def call(self, name: str, args: dict, timeout: float | None = None) -> Any:
        self.initialize()
        out = self._post({"jsonrpc": "2.0", "id": next(self.ids), "method": "tools/call",
                          "params": {"name": name, "arguments": args}}, timeout=timeout)
        if out is None:
            raise McpError(f"empty answer to {name}")
        if "error" in out:
            raise McpError(f"{name}: {out['error']}")
        res = out.get("result", {})
        if res.get("structuredContent") is not None:
            val = res["structuredContent"]
        else:
            txt = "".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")
            try:
                val = json.loads(txt) if txt else {}
            except json.JSONDecodeError:
                val = {"text": txt}
        if res.get("isError"):
            raise McpError(f"{name}: {json.dumps(val)[:300]}")
        return val

    def list_tools_full(self) -> list[dict]:
        self.initialize()
        out = self._post({"jsonrpc": "2.0", "id": next(self.ids), "method": "tools/list", "params": {}})
        return list((out or {}).get("result", {}).get("tools", []))
