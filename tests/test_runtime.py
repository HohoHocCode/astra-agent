import unittest
from unittest.mock import patch

from astra import runtime
from astra.process_backend import ProcessBackend
from astra.protocol import AstraError


class RuntimeTests(unittest.TestCase):
    def test_command_and_case_whitelist(self):
        with self.assertRaisesRegex(AstraError, "unknown_operation"):
            runtime.run_runtime("start")
        with self.assertRaisesRegex(AstraError, "unknown_task"):
            runtime.exercise("S26")

    def test_no_retry_on_owner_failure(self):
        sessions = []
        with patch("astra.process_backend.winjob.owns_listener", return_value=False):
            with self.assertRaisesRegex(AstraError, "foreign_listener"):
                runtime._investigate(sessions)
        self.assertEqual(len(sessions), 1)
        self.assertTrue(sessions[0]["cleanup_verified"])

    def test_recovery_cannot_restart_twice(self):
        sessions = []
        with patch("astra.runtime.ProcessBackend", side_effect=lambda _: ProcessBackend("crash")):
            with self.assertRaises(AstraError):
                runtime._investigate(sessions, crash_first=True)
        self.assertEqual([s["exit_code"] for s in sessions], [17, 17])

    def test_no_restart_without_cleanup_evidence(self):
        with patch.object(ProcessBackend, "_verify_release",
                          side_effect=AstraError("cleanup_unverified")), \
                patch("astra.runtime.ProcessBackend", wraps=ProcessBackend) as create:
            with self.assertRaisesRegex(AstraError, "cleanup_unverified"):
                runtime._investigate([], crash_first=True)
            self.assertEqual(create.call_count, 1)

    def test_mutable_work_is_never_replayed(self):
        with patch("astra.runtime.ProcessBackend", return_value=ProcessBackend("crash")) as create:
            with self.assertRaises(AstraError):
                runtime.run_runtime("coding")
            self.assertEqual(create.call_count, 1)

    def test_cannot_pass_with_missing_cycles(self):
        with patch("astra.runtime._check"):
            with self.assertRaisesRegex(AstraError, "unexpected_session_count"):
                runtime.run_runtime("reliability")
