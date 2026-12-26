"""Local-only HTTP client. No URL configuration, redirects, proxies, retries or fallback."""
import http.client
import math
import socket
import threading
from collections.abc import Callable
from contextlib import contextmanager

from .protocol import (
    CONTEXT, MAX_BYTES, MODEL, AstraError, Completion, Request, count,
    encode, parse_object, require, text,
)
from .responses import from_json, from_stream

HOST = "127.0.0.1"
CHAT = "/v1/chat/completions"
MODELS = "/v1/models"
HEALTH = "/health"
TRIM = "/v1/trim"


class LocalClient:
    """A single in-flight request. The mock supervisor supplies an ephemeral port and key."""

    def __init__(self, port: int, key: str, timeout: float = 5.0, *,
                 check_owner: Callable[[], None] | None = None):
        require(type(port) is int and 0 < port <= 65535, "invalid_port")
        require(key.isascii() and key.isalnum(), "invalid_session_key")
        require(math.isfinite(timeout) and 0 < timeout <= 900, "invalid_timeout")
        self._port, self._key, self._timeout = port, key, timeout
        self._check_owner = check_owner
        self._single = threading.Lock()
        self._lock = threading.Lock()
        self._socket: socket.socket | None = None
        self._reason: str | None = None
        self._closed = False

    def _interrupt(self, reason: str) -> None:
        with self._lock:
            if self._socket is not None and self._reason is None:
                self._reason = reason
                try:
                    self._socket.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass

    def cancel(self) -> None:
        self._interrupt("cancelled")

    def close(self) -> None:
        with self._lock:
            self._closed = True
            self._key = ""
        self.cancel()

    @contextmanager
    def _response(self, route: str, body=None, *, keyed=True, stream=False):
        require(route in (HEALTH, MODELS, CHAT, TRIM), "unknown_route")
        require((body is not None) == (route in (CHAT, TRIM)), "invalid_method")
        payload = encode(body) if body is not None else None
        require(payload is None or len(payload) <= MAX_BYTES, "request_too_large")
        require(self._single.acquire(blocking=False), "busy")
        connection = http.client.HTTPConnection(HOST, self._port, timeout=self._timeout)
        timer = threading.Timer(self._timeout, self._interrupt, args=("timeout",))
        try:
            with self._lock:
                require(not self._closed, "closed")
                self._reason = None
                headers = {"Connection": "close", "Content-Type": "application/json"}
                if keyed:
                    headers["Authorization"] = "Bearer " + self._key
            if self._check_owner:
                self._check_owner()
            connection.connect()
            if self._check_owner:
                self._check_owner()  # Recheck before sending headers on this connection.
            with self._lock:
                require(not self._closed, "closed")
                self._socket = connection.sock
            timer.start()
            connection.request("POST" if payload is not None else "GET", route, payload, headers)
            with connection.getresponse() as response:
                if response.status != 200:
                    raise AstraError("http_status", response.status)
                expected = "text/event-stream" if stream else "application/json"
                require(response.headers.get_content_type() == expected, "content_type")
                if response.length is not None:
                    require(0 <= response.length <= MAX_BYTES, "response_too_large")
                yield response
        except TimeoutError:
            raise AstraError("timeout") from None
        except (OSError, http.client.HTTPException, ValueError):
            raise AstraError("transport") from None
        finally:
            timer.cancel()
            if timer.ident is not None:
                timer.join()
            connection.close()
            with self._lock:
                self._socket = None
                reason = self._reason
            self._single.release()
            if reason:
                raise AstraError(reason) from None

    def _json(self, route, body=None, *, keyed=True) -> dict:
        with self._response(route, body, keyed=keyed) as http:
            raw = http.read(MAX_BYTES + 1)
            require(len(raw) <= MAX_BYTES, "response_too_large")
            require(http.length in (None, 0), "truncated_body")
            obj = parse_object(raw)
            require("error" not in obj, "remote_error")
            return obj

    def health(self) -> dict:
        reply = self._json(HEALTH)
        require(reply.get("service") == "basalt" and reply.get("status") == "ok"
                and reply.get("loaded") is True and reply.get("api_key") is True
                and reply.get("model") == MODEL and reply.get("max_context") == CONTEXT,
                "unverified_health")
        return reply

    def models(self) -> tuple[str, ...]:
        rows = self._json(MODELS).get("data")
        require(isinstance(rows, list) and len(rows) == 1 and isinstance(rows[0], dict),
                "model_count")
        model = text(rows[0].get("id"))
        require(model == MODEL, "model_mismatch")
        return (model,)

    def verify(self) -> None:
        self.health()
        try:
            self._json(MODELS, keyed=False)
        except AstraError as exc:
            if exc.status != 401:
                raise
        else:
            raise AstraError("missing_auth_enforcement")
        self.models()

    def complete(self, request: Request) -> Completion:
        return from_json(self._json(CHAT, request.wire(False)))

    def stream(self, request: Request, on_text: Callable[[str], None]) -> Completion:
        def deliver(fragment: str) -> None:
            # Closing the socket does not discard events already buffered by the parser.
            with self._lock:
                if self._reason:
                    raise AstraError(self._reason)
            on_text(fragment)
            with self._lock:
                if self._reason:
                    raise AstraError(self._reason)

        with self._response(CHAT, request.wire(True), stream=True) as http:
            return from_stream(iter(lambda: http.read1(8192), b""), deliver)

    def trim(self) -> dict:
        result = self._json(TRIM, {})
        require(result.get("status") == "ok" and count(result.get("before_mib")) > 0
                and count(result.get("after_mib")) > 0, "trim_failed")
        return result
