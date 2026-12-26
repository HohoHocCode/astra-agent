"""A bypassed fault detector must cause the reliability command to fail."""
import json
import unittest
from unittest.mock import patch

from astra import generalization_reliability as reliability
from astra.protocol import AstraError


class ReliabilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch("subprocess.Popen", side_effect=AssertionError("unexpected child")), \
                patch.object(reliability.registry, "bundle", side_effect=AssertionError("bundle")):
            cls.report = reliability.drills()

    def test_eighteen_rejections(self):
        self.assertEqual(self.report["passed"], 18)
        events = self.report["drills"]
        self.assertEqual([r["id"] for r in events], [f"G{i:02}" for i in range(1, 19)])
        self.assertTrue(all(r["passed"] and r["code"] for r in events))
        self.assertEqual(len({r["test"] for r in events}), 18)

    def test_group_coverage(self):
        groups = ("split", "history", "leakage", "pairing", "measurement", "recovery")
        self.assertEqual([r["group"] for r in self.report["drills"]],
                         [name for name in groups for _ in range(3)])

    def test_report_only_includes_rejection_metadata(self):
        decoded = json.loads(json.dumps(self.report))
        self.assertTrue(decoded["cleanup_verified"] and decoded["rollback_verified"])
        self.assertEqual(set(decoded), {"drills", "passed", "cleanup_verified", "rollback_verified"})
        for row in decoded["drills"]:
            self.assertEqual(set(row), {"group", "id", "test", "code", "passed"})

    def test_wrong_exception_never_counts(self):
        def different_failure():
            raise AstraError("unrelated")
        events = []
        with self.assertRaisesRegex(AstraError, "unexpected_generalization_failure"):
            reliability._reject(events, "split", "wrong", "expected", different_failure)
        self.assertFalse(events)

    def test_split_guard_is_exercised(self):
        with patch.object(reliability.registry, "split_guard", return_value=None), \
                self.assertRaisesRegex(AstraError, "missed_generalization_fault"):
            reliability.drills()

    def test_binding_is_exercised(self):
        with patch.object(reliability, "bind", return_value=None), \
                self.assertRaisesRegex(AstraError, "missed_generalization_fault"):
            reliability.drills()

    def test_worker_schema_is_exercised(self):
        with patch.object(reliability, "validate", return_value=None), \
                self.assertRaisesRegex(AstraError, "missed_generalization_fault"):
            reliability.drills()

    def test_input_identity_is_exercised(self):
        with patch.object(reliability, "_match", return_value=[]), \
                self.assertRaisesRegex(AstraError, "missed_generalization_fault"):
            reliability.drills()

    def test_mask_order_is_exercised(self):
        with patch.object(reliability, "attribution", return_value="neutral"), \
                self.assertRaisesRegex(AstraError, "missed_generalization_fault"):
            reliability.drills()

    def test_measurement_guard_is_exercised(self):
        with patch.object(reliability.Audit, "_pair", return_value=None), \
                self.assertRaisesRegex(AstraError, "missed_generalization_fault"):
            reliability.drills()

    def test_resume_success_requires_absent_directory(self):
        # The workspace context manager still performs real cleanup on exit.
        with patch.object(reliability.Sandbox, "resume", return_value=True), \
                self.assertRaisesRegex(AstraError, "generalization_cleanup_failed"):
            reliability._recovery([])

    def test_no_partial_completion(self):
        with patch.object(reliability, "_recovery", return_value=None), \
                self.assertRaisesRegex(AstraError, "incomplete_generalization_drills"):
            reliability.drills()
