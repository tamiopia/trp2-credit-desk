"""The relay's reply path: reply before ack, connections reused, repeats dropped, a 401 never retried."""
from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from credit_desk.intake.relay import answer_one, poll_loop
from credit_desk.tools.mcp import McpClient, Unauthorized


class Desk:
    def __init__(self, wait: float = 0.0):
        self.wait, self.calls = wait, 0

    def call(self, tool, args):
        self.calls += 1
        time.sleep(self.wait)
        return {"ok": True}


class Relay:
    def __init__(self, items=(), fail=None):
        self.items, self.fail, self.calls = list(items), fail, []

    def call(self, name, args, timeout=None):
        if name == "endpoint_inbox_next":
            time.sleep(0.02)
            return {"item": self.items.pop(0) if self.items else None}
        self.calls.append(name)
        if self.fail:
            raise self.fail
        return {"status": "accepted"}


def test_the_reply_goes_before_the_ack():
    relay = Relay()
    answer_one(Desk(), relay, "m1", "describe", {})
    assert relay.calls == ["endpoint_reply", "endpoint_inbox_ack"]


def test_a_401_on_the_reply_stops_the_desk_and_is_not_retried():
    relay, stop = Relay(fail=Unauthorized("401")), threading.Event()
    answer_one(Desk(), relay, "m1", "describe", {}, stop=stop)
    assert relay.calls == ["endpoint_reply"] and stop.is_set()


def test_a_message_handed_out_again_while_in_work_is_answered_once():
    item = {"message_id": "m1", "tool": "deliver", "args": {}}
    desk, relay, stop = Desk(wait=0.4), Relay([item, item]), threading.Event()
    t = threading.Thread(target=poll_loop, args=(desk, relay, stop), daemon=True)
    t.start()
    time.sleep(0.8)
    stop.set()
    t.join(2)
    assert desk.calls == 1 and relay.calls == ["endpoint_reply", "endpoint_inbox_ack"]


@pytest.fixture
def server():
    state = {"connections": 0, "requests": 0, "status": 200, "drop_after": None}

    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def setup(self):
            super().setup()
            state["connections"] += 1
            self.served = 0

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["content-length"])))
            state["requests"] += 1
            self.served += 1
            data = json.dumps({"jsonrpc": "2.0", "id": body.get("id"), "result": {"structuredContent": {"status": "accepted"}}}).encode()
            self.send_response(state["status"])
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            if state["drop_after"] == self.served:
                self.close_connection = True      # closed without saying so, as an idle timeout does

        def log_message(self, *a):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield state, f"http://127.0.0.1:{srv.server_address[1]}/mcp"
    srv.shutdown()


def test_calls_share_the_connections_opened_at_start_up(server):
    state, url = server
    c = McpClient(url, "tok", keep_alive=True)
    c.warm(2)
    for _ in range(6):
        assert c.call("endpoint_reply", {})["status"] == "accepted"
    assert state["connections"] == 2 and state["requests"] == 8      # two of them open the MCP session


def test_a_connection_the_server_closed_is_replaced(server):
    state, url = server
    state["drop_after"] = 1
    c = McpClient(url, "tok", keep_alive=True)
    for _ in range(3):
        assert c.call("endpoint_reply", {})["status"] == "accepted"
        time.sleep(0.05)


def test_a_401_over_a_kept_connection_is_sent_once(server):
    state, url = server
    state["status"] = 401
    with pytest.raises(Unauthorized):
        McpClient(url, "tok", keep_alive=True).call("endpoint_reply", {})
    assert state["requests"] == 1
