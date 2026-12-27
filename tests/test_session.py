import contextlib
import io
import socket
import threading
import unittest
from unittest.mock import patch

from astra.client import HOST, MODELS, LocalClient
from astra.demo import run_demo
from astra.mock import FIXTURE_TOOL, FixtureHandler, MockBackend
from astra.protocol import MODEL, AstraError, Message, Request, encode

PROMPT = Request((Message("user", "Chào Astra"),))


class SessionTests(unittest.TestCase):
    def assert_released(self, port):
        self.assertIsNotNone(port)
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.settimeout(0.4)
            self.assertNotEqual(probe.connect_ex((HOST, port)), 0)
        self.assertFalse(any(t.name == "astra-fixture" for t in threading.enumerate()))

    def test_fixture_round_trip_is_explicitly_synthetic(self):
        result = run_demo()
        self.assertTrue(result["fixture_round_trip"])
        self.assertFalse(result["model_loaded"])
        self.assertEqual(result["token_counts"], "synthetic")
        self.assertEqual([turn["calls"] for turn in result["turns"]], [1, 0])

    def test_lifecycle_and_json_sse_parity(self):
        backend = MockBackend()
        with self.assertRaises(AstraError):
            backend.health()
        with backend:
            with self.assertRaises(AstraError):
                backend.start()
            self.assertEqual(backend.models(), (MODEL,))
            self.assertTrue(backend.health()["loaded"])
            expected = backend.complete(PROMPT)
            parts = []
            self.assertEqual(expected, backend.stream(PROMPT, parts.append))
            self.assertEqual("".join(parts), "Xin chào, Astra!")
            self.assertEqual(backend.trim()["status"], "ok")
            client = backend.client
        backend.shutdown()
        self.assert_released(backend.port)
        with self.assertRaises(AstraError):
            client.health()
        with self.assertRaises(AstraError):
            backend.start()

    def test_auth_rejection_and_no_request_logging(self):
        capture = io.StringIO()
        with contextlib.redirect_stderr(capture), contextlib.redirect_stdout(capture):
            with MockBackend() as backend:
                other = LocalClient(backend.port, "synthetic")
                with self.assertRaises(AstraError) as ctx:
                    other.models()
                self.assertEqual(ctx.exception.status, 401)
                self.assertEqual(str(ctx.exception), "http_status")
                other.close()
                backend.complete(Request((Message("user", "synthetic"),), (FIXTURE_TOOL,)))
        self.assertEqual(capture.getvalue(), "")

    def test_missing_auth_enforcement_rejected_and_closed(self):
        class Broken(FixtureHandler):
            def authorized(self):
                return True
        backend = MockBackend(Broken)
        with self.assertRaisesRegex(AstraError, "missing_auth_enforcement"):
            backend.start()
        self.assert_released(backend.port)

    def test_wrong_model_rejected_and_closed(self):
        class Broken(FixtureHandler):
            def do_GET(self):
                if self.path == MODELS and self.headers.get("Authorization"):
                    self.send_body(encode({"data": [{"id": "other"}]}))
                else:
                    super().do_GET()
        backend = MockBackend(Broken)
        with self.assertRaisesRegex(AstraError, "model_mismatch"):
            backend.start()
        self.assert_released(backend.port)

    def test_disconnect_releases_session(self):
        class Disconnect(FixtureHandler):
            def do_POST(self):
                self.connection.shutdown(socket.SHUT_RDWR)
        with MockBackend(Disconnect) as backend:
            with self.assertRaises(AstraError):
                backend.complete(PROMPT)
        self.assert_released(backend.port)

    def test_timeout_does_not_deadlock(self):
        release = threading.Event()

        class Stall(FixtureHandler):
            def do_POST(self):
                release.wait(1)
        with MockBackend(Stall, timeout=0.25) as backend:
            try:
                with self.assertRaisesRegex(AstraError, "timeout"):
                    backend.complete(PROMPT)
            finally:
                release.set()
        self.assert_released(backend.port)

    def test_cancel_and_reuse_session(self):
        with MockBackend() as backend:
            received = []

            def cancel_after_one(text):
                received.append(text)
                backend.cancel()

            with self.assertRaisesRegex(AstraError, "cancelled"):
                backend.stream(PROMPT, cancel_after_one)
            self.assertEqual(received, ["Xin chào, "])
            self.assertEqual(backend.complete(PROMPT).finish, "stop")

    def test_loopback_skips_reverse_dns(self):
        with patch("socket.getfqdn", side_effect=AssertionError("unexpected DNS lookup")):
            with MockBackend() as backend:
                self.assertEqual(backend.complete(PROMPT).finish, "stop")

    def test_second_request_is_rejected_while_streaming(self):
        def callback(_):
            with self.assertRaisesRegex(AstraError, "busy"):
                backend.models()
        with MockBackend() as backend:
            self.assertEqual(backend.stream(PROMPT, callback).finish, "stop")

    def test_reject_redirect_and_never_leave_loopback(self):
        class Redirect(FixtureHandler):
            def do_POST(self):
                # Closing a Windows socket with an unread POST body can reset the
                # connection before the peer receives the 307 being tested.
                size = int(self.headers["Content-Length"])
                self.rfile.read(size)
                self.send_response(307)
                self.send_header("Location", "https://example.invalid/offline")
                self.send_header("Content-Length", "0")
                self.end_headers()

        create = socket.create_connection
        attempts = []

        def local_only(address, *args, **kwargs):
            self.assertEqual(address[0], HOST)
            attempts.append(address)
            return create(address, *args, **kwargs)

        with patch("socket.create_connection", local_only):
            with MockBackend(Redirect) as backend:
                with self.assertRaises(AstraError) as failure:
                    backend.complete(PROMPT)
                self.assertEqual(failure.exception.status, 307)
                self.assertEqual(attempts, [(HOST, backend.port)] * 4)

    def test_wrong_content_type_rejected(self):
        class Wrong(FixtureHandler):
            def reply(self, body):
                # Let the normal handler consume the POST before closing the socket.
                return "text/plain", b"{}"
        with MockBackend(Wrong) as backend:
            with self.assertRaisesRegex(AstraError, "content_type"):
                backend.complete(PROMPT)

    def test_cleanup_on_caller_error(self):
        with self.assertRaisesRegex(RuntimeError, "caller"):
            with MockBackend() as backend:
                raise RuntimeError("caller")
        self.assert_released(backend.port)
