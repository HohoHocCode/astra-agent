import http.client
import os
import subprocess
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from astra import winjob
from astra.client import LocalClient
from astra.process_backend import ProcessBackend
from astra.protocol import MODEL, AstraError, Message, Request, parse_object


class ProcessTests(unittest.TestCase):
    def assertClean(self, worker):
        self.assertEqual(worker.events[-1], "closed")
        self.assertTrue(worker.metrics["cleanup_verified"])
        self.assertEqual(worker.metrics["remaining_workers"], 0)
        self.assertTrue(worker.metrics["worker_listener_released"])
        self.assertIsNone(worker._child)
        self.assertIsNone(worker._client)
        if worker.port:
            self.assertFalse(winjob.owns_listener(worker.port, worker.pid))

    def test_fixed_profiles_and_deadlines(self):
        for options in ({"profile": "unspecified"}, {"request_timeout": float("inf")},
                        {"startup_timeout": False}, {"startup_timeout": 0}):
            with self.assertRaises(AstraError):
                ProcessBackend(**options)

    def test_identity_and_least_privilege(self):
        with ProcessBackend() as worker:
            self.assertNotEqual(worker.pid, os.getpid())
            self.assertTrue(winjob.owns_listener(worker.port, worker.pid))
            self.assertFalse(winjob.owns_listener(worker.port, os.getpid()))
            self.assertEqual(worker._job.active(), 1)
            self.assertEqual(worker._child.args[1:4], ["-I", "-B", "-S"])
            self.assertEqual(len(worker._child.args), 5)
            client = worker._client
            self.assertNotIn(client._key, repr(worker.metrics))
            self.assertNotIn(client._key, repr(worker._child.args))
            with self.assertRaisesRegex(AstraError, "http_status") as caught:
                LocalClient(worker.port, "WrongFixtureKey").models()
            self.assertEqual(caught.exception.status, 401)
            self.assertEqual(worker.models(), (MODEL,))
        self.assertEqual(client._key, "")
        self.assertClean(worker)
        worker.shutdown()
        with self.assertRaisesRegex(AstraError, "invalid_lifecycle"):
            worker.start()
        with self.assertRaisesRegex(AstraError, "not_running"):
            worker.health()

    def test_startup_refuses_wrong_owner_before_connect(self):
        worker = ProcessBackend()
        with patch("astra.winjob.owns_listener", return_value=False), \
                patch.object(http.client.HTTPConnection, "connect") as connect:
            with self.assertRaisesRegex(AstraError, "foreign_listener"):
                worker.start()
            connect.assert_not_called()
        self.assertClean(worker)

    def test_recheck_before_headers_and_no_reuse_on_owner_loss(self):
        with ProcessBackend() as worker:
            with patch("astra.winjob.owns_listener", side_effect=[True, False]), \
                    patch.object(http.client.HTTPConnection, "request") as send:
                with self.assertRaisesRegex(AstraError, "foreign_listener"):
                    worker.models()
                send.assert_not_called()
            with self.assertRaisesRegex(AstraError, "not_running"):
                worker.health()
        self.assertClean(worker)

    def test_assignment_failure_stops_blocked_worker(self):
        worker = ProcessBackend()
        with patch.object(winjob.Job, "assign", side_effect=AstraError("job_assignment_failed")):
            with self.assertRaisesRegex(AstraError, "job_assignment_failed"):
                worker.start()
        self.assertIsNone(worker.port)
        self.assertNotIn("verifying", worker.events)
        self.assertClean(worker)

    def test_bad_identity_and_authentication_stop_startup(self):
        for reason in ("model_mismatch", "missing_auth_enforcement"):
            worker = ProcessBackend()
            with patch.object(LocalClient, "verify", side_effect=AstraError(reason)):
                with self.assertRaisesRegex(AstraError, reason):
                    worker.start()
            self.assertNotIn("ready", worker.events)
            self.assertClean(worker)

    def test_stalled_worker_has_bounded_forced_cleanup(self):
        worker = ProcessBackend("stall", request_timeout=1)
        with self.assertRaisesRegex(AstraError, "timeout"):
            with worker:
                worker.complete(Request((Message("user", "sample"),)))
        self.assertTrue(worker.metrics["forced_stop"])
        self.assertClean(worker)

    def test_interrupt_and_caller_exception_clean_up(self):
        for failure in (KeyboardInterrupt, ValueError):
            with self.assertRaises(failure):
                with ProcessBackend() as worker:
                    raise failure
            self.assertClean(worker)

    def test_abrupt_supervisor_exit_removes_listener(self):
        root = Path(__file__).resolve().parents[1]
        script = """
import json, os, sys
sys.path.insert(0, 'src')
from astra.process_backend import ProcessBackend
worker = ProcessBackend()
worker.start()
print(json.dumps(dict(port=worker.port, pid=worker.pid)), flush=True)
os._exit(19)
"""
        result = subprocess.run([sys.executable, "-I", "-B", "-S", "-c", script], cwd=root,
                                timeout=12, capture_output=True, shell=False)
        self.assertEqual(result.returncode, 19)
        worker = parse_object(result.stdout)
        deadline = time.monotonic() + 3
        while winjob.owns_listener(worker["port"], worker["pid"]):
            self.assertLess(time.monotonic(), deadline)
            time.sleep(.02)
        # The new instance must also be able to obtain the session lease.
        with ProcessBackend() as replacement:
            self.assertEqual(replacement.models(), (MODEL,))
        self.assertClean(replacement)

    def test_failed_release_is_never_reported_clean(self):
        worker = ProcessBackend()
        worker.start()
        with patch.object(worker, "_verify_release", side_effect=AstraError("cleanup_unverified")):
            with self.assertRaisesRegex(AstraError, "cleanup_unverified"):
                worker.shutdown()
        self.assertFalse(worker.metrics["cleanup_verified"])
        self.assertEqual(worker.events[-1], "cleanup_failed")
        self.assertIsNone(worker._job.handle)
        with self.assertRaisesRegex(AstraError, "cleanup_unverified"):
            worker.shutdown()
