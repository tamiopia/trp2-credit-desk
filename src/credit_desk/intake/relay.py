"""Relay worker: connects OUT to Sim Hours and polls the endpoint's inbox, so the desk needs no
public address. The same transport as the Week 3 agent (endpoint_inbox_next, endpoint_inbox_ack,
endpoint_reply). Each call is answered on its own thread, so a slow deliver never holds up status.

  credit-desk run        # SIMHOURS_RELAY_MCP_URL and SIMHOURS_RELAY_KEY from the environment
"""
from __future__ import annotations

import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from ..tools.mcp import McpClient, McpError, Unauthorized


def log(msg: str) -> None:
    print(f"[credit-desk {time.strftime('%H:%M:%S')}] {msg}", flush=True)


def _reply(relay: McpClient, payload: dict, tries: int = 4) -> None:
    for i in range(tries):
        try:
            relay.call("endpoint_reply", payload, timeout=10)
            return
        except McpError as ex:
            if i == tries - 1:
                raise
            log(f"reply failed (try {i + 1}): {ex}")
            time.sleep(0.3 * (2 ** i))


def _ack(relay: McpClient, mid: str) -> None:
    for i in range(3):
        try:
            relay.call("endpoint_inbox_ack", {"message_id": mid}, timeout=8)
            return
        except McpError:
            time.sleep(0.5 * (2 ** i))


def answer_one(fd, relay: McpClient, mid: str, tool: str, args: dict) -> None:
    try:
        out = fd.call(tool, args)
        _reply(relay, {"message_id": mid, "output": out})
        if tool != "status":
            log(f"{tool} -> {json.dumps(out, default=str)[:160]}")
    except Exception as ex:  # always answer
        log(f"{tool} failed: {ex}")
        try:
            _reply(relay, {"message_id": mid, "error": str(ex)[:300]})
        except McpError:
            pass


def poll_loop(fd, relay: McpClient, stop: threading.Event) -> None:
    pool = ThreadPoolExecutor(max_workers=8, thread_name_prefix="answer")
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
        mid = item.get("message_id") or item.get("id")
        pool.submit(_ack, relay, mid)
        if item.get("kind") == "webhook":
            body = item.get("body") or {}
            if isinstance(body, str):
                body = json.loads(body)
            tool, args = "deliver", body
        else:
            tool = item.get("tool") or item.get("name")
            args = item.get("args") or item.get("arguments") or {}
        if item.get("deadline_wall_ms") and isinstance(args, dict):
            args = {**args, "_deadline_wall_ms": item["deadline_wall_ms"]}
        pool.submit(answer_one, fd, relay, mid, tool, args)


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
    relay = McpClient(url, key, client_name="trp2-credit-desk")
    stop = threading.Event()
    threading.Thread(target=poll_loop, args=(fd, relay, stop), daemon=True).start()
    log(f"polling the relay; data in {fd.data}; run ONE desk per relay")
    try:
        while not stop.is_set():
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    return 0
