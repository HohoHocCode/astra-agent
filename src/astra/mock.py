"""In-process scripted fixture. Only the OS chooses the loopback test port."""
from __future__ import annotations

import hmac
import secrets
import threading
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import TCPServer

from .client import CHAT, HEALTH, HOST, MODELS, TRIM, LocalClient
from .protocol import (
    CONTEXT, MAX_BYTES, MODEL, AstraError, Completion, Request, encode,
    parse_object, require,
)

FIXTURE_TOOL = {
    "type": "function",
    "function": {
        "name": "get_fixture_value",
        "description": "Read a value from the in-memory example.",
        "parameters": {
            "type": "object",
            "properties": {"key": {"type": "string", "enum": ["sample"]}},
            "required": ["key"],
            "additionalProperties": False,
        },
    },
}

# Arbitrary counters exercise serialization. They are deliberately not measured tokens.
USAGE = {"prompt_tokens": 24, "completion_tokens": 8, "total_tokens": 32,
         "prompt_tokens_details": {"cached_tokens": 6},
         "completion_tokens_details": {"reasoning_tokens": 2}}


def chunk(delta=None, finish=None, *, usage=None) -> dict:
    rows = [] if delta is None else [{"index": 0, "delta": delta, "finish_reason": finish}]
    return {"id": "mock-1", "object": "chat.completion.chunk", "model": MODEL,
            "choices": rows, "usage": usage}


def sse(*objects: dict, done=True) -> bytes:
    events = [b": fixture\r\n\r\n"]
    events.extend(b"data: " + encode(obj) + b"\r\n\r\n" for obj in objects)
    if done:
        events.append(b"data: [DONE]\r\n\r\n")
    return b"".join(events)


def scripted_reply(body: dict) -> tuple[str, bytes]:
    """Deterministic transcript, with the second turn dependent on the supplied result."""
    require(body.get("model") == MODEL, "model")
    messages = body.get("messages")
    require(isinstance(messages, list) and messages and isinstance(messages[-1], dict), "history")
    last = messages[-1]
    call = {"type": "function", "id": "fixture_1",
            "function": {"name": "get_fixture_value", "arguments": '{"key":"sample"}'}}
    thought = "Fixture reasoning."
    deltas = [{"role": "assistant", "content": ""}, {"reasoning_content": thought}]
    message = {"role": "assistant", "reasoning_content": thought}
    finish = "stop"
    if last.get("role") == "tool":
        require(last.get("tool_call_id") == call["id"] and len(messages) >= 3
                and messages[-2].get("role") == "assistant"
                and messages[-2].get("tool_calls") == [call], "history")
        result = parse_object(last.get("content"))
        value = result.get("value")
        require(isinstance(value, str) and len(value) <= 64, "value")
        message["content"] = "Giá trị: " + value
        deltas.extend([{"content": "Giá trị: "}, {"content": value}])
    elif body.get("tools") == [FIXTURE_TOOL] and body.get("tool_choice") != "none":
        finish = "tool_calls"
        message.update(content=None, tool_calls=[call])
        deltas.append({"tool_calls": [
            {"index": 0, "type": "function", "id": call["id"],
             "function": {"name": call["function"]["name"], "arguments": ""}}]})
        for part in ('{"key":', '"sample"}'):
            deltas.append({"tool_calls": [{"index": 0, "function": {"arguments": part}}]})
    else:
        message["content"] = "Xin chào, Astra!"
        deltas.extend([{"content": "Xin chào, "}, {"content": "Astra!"}])
    if body.get("stream"):
        require(body.get("stream_options") == {"include_usage": True}, "usage")
        return "text/event-stream", sse(*(chunk(delta) for delta in deltas),
                                        chunk({}, finish), chunk(usage=USAGE))
    return "application/json", encode({
        "id": "mock-1", "object": "chat.completion", "model": MODEL,
        "choices": [{"index": 0, "message": message, "finish_reason": finish}],
        "usage": USAGE,
    })


class _LoopbackServer(HTTPServer):
    allow_reuse_address = False
    authorization: bytes

    def server_bind(self):
        # The numeric loopback endpoint needs no reverse hostname lookup.
        TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address


class FixtureHandler(BaseHTTPRequestHandler):
    server_version = "AstraFixture"

    def log_message(self, *args):
        pass  # Disable request logging, including on malformed requests.

    def setup(self):
        super().setup()
        self.connection.settimeout(2)

    def send_body(self, payload: bytes, kind="application/json", status=200):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def authorized(self) -> bool:
        supplied = self.headers.get("Authorization", "").encode("latin-1")
        if hmac.compare_digest(supplied, self.server.authorization):
            return True
        self.send_body(b'{"error":"authentication required"}', status=401)
        return False

    def do_GET(self):
        if self.path == HEALTH:
            self.send_body(encode(dict(service="basalt", status="ok", loaded=True,
                                       model=MODEL, api_key=True, max_context=CONTEXT)))
        elif self.path != MODELS:
            self.send_body(b"{}", status=404)
        elif self.authorized():
            self.send_body(encode({"object": "list", "data": [{"id": MODEL}]}))

    def reply(self, body: dict) -> tuple[str, bytes]:
        return scripted_reply(body)

    def do_POST(self):
        try:
            if not self.authorized():
                return
            size = int(self.headers.get("Content-Length", 0))
            require(0 < size <= MAX_BYTES, "size")
            body = parse_object(self.rfile.read(size))
            if self.path == TRIM:
                self.send_body(encode(dict(status="ok", before_mib=2, after_mib=1)))
            elif self.path == CHAT:
                kind, payload = self.reply(body)
                self.send_body(payload, kind)
            else:
                self.send_body(b"{}", status=404)
        except (AstraError, ValueError, AttributeError):
            self.send_body(b'{"error":"fixture contract"}', status=400)
        except OSError:
            pass  # Client disconnected on cancellation.


class MockBackend:
    """Own the server, client and ephemeral key for exactly one CPU test session."""

    def __init__(self, handler=FixtureHandler, timeout: float = 5.0):
        self._handler, self._timeout = handler, timeout
        self._client: LocalClient | None = None
        self._server: _LoopbackServer | None = None
        self._thread: threading.Thread | None = None
        self.port: int | None = None
        self._closed = False

    def preflight(self) -> None:
        require(not self._closed and self._server is None, "invalid_lifecycle")

    def start(self) -> None:
        self.preflight()
        server = self._server = _LoopbackServer((HOST, 0), self._handler)
        try:
            self.port = server.server_port
            key = secrets.token_hex(32)
            server.authorization = ("Bearer " + key).encode("ascii")
            self._client = LocalClient(self.port, key, self._timeout)
            self._thread = threading.Thread(
                target=server.serve_forever, args=(0.01,), name="astra-fixture", daemon=True,
            )
            self._thread.start()
            self._client.verify()
        except BaseException:
            self.shutdown()
            raise

    @property
    def client(self) -> LocalClient:
        require(self._client is not None and not self._closed, "not_running")
        return self._client

    def health(self) -> dict:
        return self.client.health()

    def models(self) -> tuple[str, ...]:
        return self.client.models()

    def complete(self, request: Request) -> Completion:
        return self.client.complete(request)

    def stream(self, request: Request, on_text: Callable[[str], None]) -> Completion:
        return self.client.stream(request, on_text)

    def trim(self) -> dict:
        return self.client.trim()

    def cancel(self) -> None:
        self.client.cancel()

    def shutdown(self) -> None:
        if self._closed:
            return
        self._closed = True
        if self._client is not None:
            self._client.close()
            self._client = None
        if self._server is not None:
            if self._thread is not None and self._thread.is_alive():
                self._server.shutdown()
                self._thread.join()
            self._server.authorization = b""
            self._server.server_close()
            self._server = None

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, *exc):
        self.shutdown()
