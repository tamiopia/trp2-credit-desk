"""End to end over real HTTP: a fake relay and a fake run's MCP tool server, both local.

The desk polls the relay, answers describe/start_session/deliver, reads the run's tools/list,
fills arguments from its schema (here the run names them borrower_id and new_limit), and works
the week. A repeat deliver gets the first answer and sends nothing new.
"""
from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from credit_desk.intake.frontdoor import FrontDoor
from credit_desk.intake.relay import poll_loop
from credit_desk.runner import DeskRunner
from credit_desk.tools import DeskTools, FakeDesk, McpClient

SCHEMAS = {
    "credit_open_desk": {"type": "object", "properties": {}},
    "credit_read_desk": {"type": "object", "properties": {}},
    "credit_read_file": {"type": "object", "properties": {"borrower_id": {"type": "string"}}},
    "credit_read_statement": {"type": "object", "properties": {"borrower_id": {"type": "string"}, "from_week": {"type": "integer"},
                                                                "to_week": {"type": "integer"}}},
    "credit_read_page": {"type": "object", "properties": {"page": {"type": "string"}}},
    "credit_set_limit": {"type": "object", "properties": {"borrower_id": {"type": "string"}, "new_limit": {"type": "number"},
                                                          "reason": {"type": "string"}}},
    "credit_ask_security": {"type": "object", "properties": {"borrower_id": {"type": "string"}, "reason": {"type": "string"}}},
    "credit_send_officer": {"type": "object", "properties": {"borrower_id": {"type": "string"}}},
    "credit_file_outlook": {"type": "object", "properties": {"outlooks": {"type": "array", "items": {"properties": {
        "borrower_id": {"type": "string"}, "chance_pct": {"type": "integer"}}}}}},
}
BACK = {"borrower_id": "borrower", "new_limit": "limit"}


def serve(handler_fn):
    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["content-length"])) or b"{}")
            if self.headers.get("authorization") != "Bearer tok":
                self.send_response(401)
                self.end_headers()
                return
            out = handler_fn(body)
            data = json.dumps(out).encode() if out is not None else b""
            self.send_response(200)
            self.send_header("content-type", "application/json")
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/mcp"


def test_relay_round_trip(tmp_path):
    desk = FakeDesk(seed=6)
    desk.borrowers["B01"]["limit"] += 2000                 # over the funds, so one limit has to come down
    desk.advance()
    world_calls = []

    def world(body):
        if body.get("method") == "tools/list":
            return {"jsonrpc": "2.0", "id": body["id"], "result": {"tools": [{"name": n, "inputSchema": s} for n, s in SCHEMAS.items()]}}
        if body.get("method") != "tools/call":
            return {"jsonrpc": "2.0", "id": body.get("id"), "result": {}} if "id" in body else None
        name, args = body["params"]["name"], body["params"]["arguments"]
        world_calls.append((name, args))
        kw = {BACK.get(k, k): v for k, v in args.items()}
        if name == "credit_file_outlook":
            kw = {"chances": {o["borrower_id"]: o["chance_pct"] for o in args["outlooks"]}}
        out = desk.call(name.replace("credit_", ""), **kw)
        return {"jsonrpc": "2.0", "id": body["id"], "result": {"structuredContent": out, "content": []}}

    wsrv, wurl = serve(world)
    inbox = [
        {"message_id": "m1", "tool": "describe", "args": {}},
        {"message_id": "m2", "tool": "start_session", "args": {"run_id": "e2e", "world": {"mcp_url": wurl, "operator_token": "tok"}}},
        {"message_id": "m3", "tool": "deliver", "args": {"event_id": "t1", "kind": "week.opened", "payload": {"week": 1}}},
        {"message_id": "m4", "tool": "deliver", "args": {"event_id": "t1", "kind": "week.opened", "payload": {"week": 1}}},
    ]
    replies = {}

    def relay(body):
        if body.get("method") != "tools/call":
            return {"jsonrpc": "2.0", "id": body.get("id"), "result": {}} if "id" in body else None
        name, args = body["params"]["name"], body["params"]["arguments"]
        out = {}
        if name == "endpoint_inbox_next":
            if inbox and (not inbox[0]["message_id"] in ("m3", "m4") or "m2" in replies) and (inbox[0]["message_id"] != "m4" or "m3" in replies):
                out = {"item": inbox.pop(0)}
            else:
                time.sleep(0.05)
        elif name == "endpoint_reply":
            replies[args["message_id"]] = args.get("output")
        return {"jsonrpc": "2.0", "id": body["id"], "result": {"structuredContent": out, "content": []}}

    rsrv, rurl = serve(relay)
    fd = FrontDoor(tmp_path / "fd", desk_factory=lambda rid, url, tok: DeskRunner(
        rid, DeskTools(url, tok), llm=None, data_dir=tmp_path / "data", runs_dir=tmp_path / "runs"))
    stop = threading.Event()
    threading.Thread(target=poll_loop, args=(fd, McpClient(rurl, "tok", keep_alive=True), stop), daemon=True).start()
    t0 = time.time()
    while len(replies) < 4 and time.time() - t0 < 30:
        time.sleep(0.1)
    stop.set()
    wsrv.shutdown()
    rsrv.shutdown()
    assert replies["m1"]["contract"] == "operator"
    assert replies["m2"]["accepted"] is True
    assert replies["m3"]["status"] == "handled" and replies["m4"] == replies["m3"]
    sets = [a for n, a in world_calls if n == "credit_set_limit"]
    assert sets and len({a["borrower_id"] for a in sets}) == len(sets)         # the same week delivered twice sets each limit once
    assert all(set(a) == {"borrower_id", "new_limit", "reason"} for a in sets)
    assert sum(1 for n, _ in world_calls if n == "credit_open_desk") == 1
    steps = (tmp_path / "runs" / "e2e" / "steps.jsonl").read_text(encoding="utf-8")
    assert "tok" not in steps.replace("tokens", "")          # the run token never reaches the run files
