"""A small MCP client (JSON-RPC over streamable HTTP). Same shape as the Week 3 client that ran
every graded Week 3 run. A 401 means the run is over: it raises Unauthorized and is never retried.

keep_alive=True keeps a few connections open between calls: a new TLS connection can cost a second
or more, a health check allows five in all, and a week needs some thirty calls. A call made with
resend=False (the run's writes) is never sent a second time when its connection drops.
"""
from __future__ import annotations

import http.client
import itertools
import json
import select
import threading
import urllib.error
import urllib.request
from collections import deque
from typing import Any
from urllib.parse import urlsplit


class McpError(Exception):
    """code: the tool's own error code when it answered and said no; None when the call didn't get through."""

    def __init__(self, msg: str = "", code: str | None = None):
        super().__init__(msg)
        self.code = code


class Unauthorized(McpError):
    """401: the token is over (run ended, expired or revoked). Never retry."""


class KeepAlive:
    """Open HTTP connections, reused. Each call takes the one idle longest, so the steady polling keeps
    every one of them in use and a reply finds a live one. A connection serves one call at a time."""

    def __init__(self, url: str, max_idle: int = 3):
        self.max_idle = max_idle
        u = urlsplit(url)
        self.secure, self.host, self.port = u.scheme == "https", u.hostname, u.port
        self.path = (u.path or "/") + (f"?{u.query}" if u.query else "")
        self.idle: deque[http.client.HTTPConnection] = deque()
        self.lock = threading.Lock()

    def _open(self, timeout: float) -> http.client.HTTPConnection:
        cls = http.client.HTTPSConnection if self.secure else http.client.HTTPConnection
        conn = cls(self.host, self.port, timeout=timeout)
        conn.connect()
        return conn

    def _take(self) -> http.client.HTTPConnection | None:
        while True:
            with self.lock:
                if not self.idle:
                    return None
                conn = self.idle.popleft()
            # an idle connection with something to read was closed by the server
            if conn.sock is not None and not select.select([conn.sock], [], [], 0)[0]:
                return conn
            conn.close()

    def _give(self, conn: http.client.HTTPConnection) -> None:
        if conn.sock is not None:           # None: the server asked to close it
            with self.lock:
                if len(self.idle) < self.max_idle:
                    self.idle.append(conn)
                    return
        conn.close()

    def warm(self, n: int, timeout: float) -> None:
        for _ in range(n):
            self._give(self._open(timeout))

    def post(self, data: bytes, headers: dict, timeout: float, resend: bool = True) -> tuple[int, Any, str]:
        conn = self._take()
        reused = conn is not None
        while True:
            if conn is None:
                conn = self._open(timeout)
            try:
                conn.sock.settimeout(timeout)
                conn.request("POST", self.path, body=data, headers=headers)
                r = conn.getresponse()
                out = r.status, r.headers, r.read().decode("utf-8", "replace")
            except (http.client.RemoteDisconnected, ConnectionError):
                conn.close()
                if not reused or not resend:
                    raise
                conn, reused = None, False  # closed while idle: once more on a new connection
                continue
            except BaseException:
                conn.close()
                raise
            self._give(conn)
            return out


class McpClient:
    def __init__(self, url: str, token: str | None = None, timeout: float = 30.0,
                 client_name: str = "trp2-credit-desk", headers: dict | None = None, keep_alive: bool = False, max_idle: int = 3):
        self.url, self.token, self.timeout, self.name = url, token, timeout, client_name
        self.extra_headers = dict(headers or {})
        self.sid: str | None = None
        self.ids = itertools.count(1)
        self._init_done = False
        self._init_lock = threading.Lock()
        # behind a system proxy urllib does the work, as before
        self.conns = KeepAlive(url, max_idle) if keep_alive and urlsplit(url).scheme not in urllib.request.getproxies() else None

    def warm(self, n: int = 2) -> None:
        """Open connections before the first message, so no answer waits for a TLS handshake."""
        if self.conns is not None:
            try:
                self.conns.warm(n, self.timeout)
            except OSError as e:
                raise McpError(f"cannot reach the MCP server: {e}") from e

    def _send(self, data: bytes, headers: dict, timeout: float, resend: bool = True) -> tuple[str, str]:
        """Returns body and content type."""
        if self.conns is not None:
            try:
                status, h, body = self.conns.post(data, headers, timeout, resend)
            except (OSError, http.client.HTTPException) as e:
                raise McpError(f"cannot reach the MCP server: {e or type(e).__name__}") from e
            if status == 401:
                raise Unauthorized("HTTP 401: the token is over or wrong")
            if status >= 300:
                raise McpError(f"HTTP {status}: {body[:200]}")
        else:
            req = urllib.request.Request(self.url, data=data, headers=headers, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    h, body = r.headers, r.read().decode()
            except urllib.error.HTTPError as e:
                if e.code == 401:
                    raise Unauthorized("HTTP 401: the run's token is over; start a new run") from e
                raise McpError(f"HTTP {e.code}: {e.read().decode()[:200]}") from e
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                raise McpError(f"cannot reach the MCP server: {e}") from e
        self.sid = h.get("mcp-session-id") or self.sid
        return body, h.get("content-type", "")

    def _post(self, payload: dict, timeout: float | None = None, resend: bool = True) -> dict | None:
        data = json.dumps(payload).encode()
        headers = {"content-type": "application/json", "accept": "application/json, text/event-stream",
                   **self.extra_headers}
        if self.token:
            headers["authorization"] = f"Bearer {self.token}"
        if self.sid:
            headers["mcp-session-id"] = self.sid
        body, ctype = self._send(data, headers, timeout or self.timeout, resend)
        if not body.strip():
            return None
        if "text/event-stream" in ctype:
            msgs = [json.loads(line[5:]) for line in body.splitlines() if line.startswith("data:") and line[5:].strip()]
            return msgs[-1] if msgs else None
        return json.loads(body)

    def initialize(self) -> None:
        with self._init_lock:             # several reads may start at once; one of them opens the session
            if self._init_done:
                return
            self._post({"jsonrpc": "2.0", "id": next(self.ids), "method": "initialize",
                        "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                                   "clientInfo": {"name": self.name, "version": "0.2.0"}}})
            self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})
            self._init_done = True

    def call(self, name: str, args: dict, timeout: float | None = None, resend: bool = True) -> Any:
        self.initialize()
        out = self._post({"jsonrpc": "2.0", "id": next(self.ids), "method": "tools/call",
                          "params": {"name": name, "arguments": args}}, timeout=timeout, resend=resend)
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
            err = val.get("error") if isinstance(val, dict) else None
            raise McpError(f"{name}: {json.dumps(val)[:300]}", code=str(err["code"]) if isinstance(err, dict) and err.get("code") else None)
        return val

    def list_tools_full(self) -> list[dict]:
        self.initialize()
        out = self._post({"jsonrpc": "2.0", "id": next(self.ids), "method": "tools/list", "params": {}})
        return list((out or {}).get("result", {}).get("tools", []))
