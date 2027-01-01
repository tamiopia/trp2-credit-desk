"""Relay worker: connects OUT to Sim Hours and polls the endpoint's inbox, so the desk needs no
public address. The same transport as the Week 3 agent (endpoint_inbox_next, endpoint_inbox_ack,
endpoint_reply). Each call is answered on its own thread, so a slow deliver never holds up status.
The reply goes first and the ack after it, over connections kept open between calls.

  credit-desk run        # SIMHOURS_RELAY_MCP_URL and SIMHOURS_RELAY_KEY from the environment
"""
from __future__ import annotations

import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from ..tools.mcp import McpClient, McpError, Unauthorized


def log(msg: str) -> None:
    now = time.time()
    print(f"[credit-desk {time.strftime('%H:%M:%S', time.localtime(now))}.{int(now % 1 * 1000):03d}] {msg}", flush=True)


def _reply(relay: McpClient, payload: dict, tries: int = 4) -> dict:
    for i in range(tries):
        try:
            return relay.call("endpoint_reply", payload, timeout=10) or {}
        except Unauthorized:
            raise                 # a 401 is never retried
        except McpError as ex:
            if i == tries - 1:
                raise
            log(f"reply failed (try {i + 1}): {ex}")
            time.sleep(0.3 * (2 ** i))
    return {}


def _ack(relay: McpClient, mid: str) -> None:
    for i in range(3):
        try:
            relay.call("endpoint_inbox_ack", {"message_id": mid}, timeout=8)
            return
        except Unauthorized:
            raise
        except McpError:
            time.sleep(0.5 * (2 ** i))


def deadline_ms(item: dict) -> float | None:
    """When the answer must be in, as wall-clock ms. The relay sends `deadline` as an ISO time; a number
    in ms or s is read too."""
    for k in ("deadline_wall_ms", "deadline_ms", "deadline"):
        v = item.get(k)
        if isinstance(v, str):
            try:
                v = datetime.fromisoformat(v.replace("Z", "+00:00")).timestamp() * 1000
            except ValueError:
                continue
        if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 1e9:
            return v if v > 1e11 else v * 1000.0
    return None


class InFlight:
    """Messages being answered now. The ack goes after the reply, so the relay hands a slow deliver out
    again after 30 s: that repeat is dropped, and the first answer is the one sent. A message whose
    reply failed leaves the list un-acked, so the relay can hand it out again."""

    def __init__(self) -> None:
        self.ids: set[str] = set()
        self.lock = threading.Lock()

    def add(self, mid: str) -> bool:
        with self.lock:
            if mid in self.ids:
                return False
            self.ids.add(mid)
            return True

    def remove(self, mid: str) -> None:
        with self.lock:
            self.ids.discard(mid)


def answer_one(fd, relay: McpClient, mid: str, tool: str, args: dict, received: float | None = None,
               stop: threading.Event | None = None, in_flight: InFlight | None = None) -> None:
    t0 = received or time.time()
    try:
        try:
            out = fd.call(tool, args)
            payload = {"message_id": mid, "output": out}
            log(f"{tool} {mid}: answer ready at +{time.time() - t0:.2f}s")
        except Exception as ex:  # always answer
            log(f"{tool} {mid} failed: {ex}")
            out, payload = None, {"message_id": mid, "error": str(ex)[:300]}
        sent = _reply(relay, payload)
        log(f"{tool} {mid}: endpoint_reply returned at +{time.time() - t0:.2f}s, status {sent.get('status', '?')}")
        if out is not None and tool != "status":
            log(f"{tool} -> {json.dumps(out, default=str)[:160]}")
        _ack(relay, mid)
    except Unauthorized:
        log("relay answered 401: the endpoint key is wrong or revoked. Not retrying.")
        if stop is not None:
            stop.set()
    except McpError as ex:
        log(f"{tool} {mid}: no reply sent, +{time.time() - t0:.2f}s: {ex}")
    finally:
        if in_flight is not None:
            in_flight.remove(mid)


def poll_loop(fd, relay: McpClient, stop: threading.Event) -> None:
    pool = ThreadPoolExecutor(max_workers=8, thread_name_prefix="answer")
    in_flight = InFlight()
    backoff = 0.5
    while not stop.is_set():
        try:
            out = relay.call("endpoint_inbox_next", {"wait_s": 10}, timeout=30)
            backoff = 0.5
        except Unauthorized:
            log("relay answered 401: the endpoint key is wrong or revoked. Not retrying.")
            stop.set()
            return
        except McpError as ex:
            log(f"relay poll failed: {ex}; retrying in {backoff:.1f}s")
            time.sleep(backoff)
            backoff = min(backoff * 2, 10)
            relay._init_done = False
            continue
        item = (out or {}).get("item") or (out or {}).get("message")
        if not item:
            continue
        received = time.time()
        mid = item.get("message_id") or item.get("id")
        if not in_flight.add(mid):
            log(f"{mid}: handed out again while still being answered; the first answer will be sent")
            continue
        if item.get("kind") == "webhook":
            body = item.get("body") or {}
            if isinstance(body, str):
                body = json.loads(body)
            tool, args = "deliver", body
        else:
            tool = item.get("tool") or item.get("name")
            args = item.get("args") or item.get("arguments") or {}
        due = deadline_ms(item)
        if due and isinstance(args, dict):
            args = {**args, "_deadline_wall_ms": due}
        log(f"{tool} {mid}: received (sent_at {item.get('sent_at', '?')}, deadline {item.get('deadline', '?')})")
        pool.submit(answer_one, fd, relay, mid, tool, args, received, stop, in_flight)


def main() -> int:
    from ..settings import load_settings

    load_settings()           # loads .env before any variable is read
    url = os.environ.get("SIMHOURS_RELAY_MCP_URL")
    key = os.environ.get("SIMHOURS_RELAY_KEY")
    if not url or not key:
        log("set SIMHOURS_RELAY_MCP_URL and SIMHOURS_RELAY_KEY in your shell (see .env.example)")
        return 2
    if not (os.environ.get("GROQ_API_KEY") or "").strip():
        log("WARNING: GROQ_API_KEY is not set. The judge can't run, so every week the code holds limits "
            "(no raises) and files base-rate outlooks. Set it in .env for a real run.")
    from ..runner import make_frontdoor

    fd = make_frontdoor()
    fd.describe()             # built once now, so a health check only has to send it
    relay = McpClient(url, key, client_name="trp2-credit-desk", keep_alive=True)
    try:
        relay.warm()
    except McpError as ex:
        log(f"could not open the relay connections yet: {ex}")
    stop = threading.Event()
    threading.Thread(target=poll_loop, args=(fd, relay, stop), daemon=True).start()
    log(f"polling the relay; data in {fd.data}; run ONE desk per relay")
    try:
        while not stop.is_set():
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    return 0
