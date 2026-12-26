import unittest
from dataclasses import replace
from unittest.mock import patch

from astra import checkout_suite as s
from astra.agent import Limits, drive, run
from astra.change_manager import ChangeManager
from astra.mock import MockBackend
from astra.multi_coding import LIMITS, TASKS, _review, exercise, handler, verify
from astra.multi_fixture import CheckoutRegistry
from astra.protocol import AstraError, ToolCall
from test_agent import Sequence, calls


class MultiCodingTests(unittest.TestCase):
    def test_preview_review_rejects_omitted_file(self):
        actions = [("read_file", {"path": p}) for p in s.PAIR]
        rows = [{"lines": s.SOURCE[p].splitlines()} for p in s.PAIR]
        for path, variant in zip(s.PAIR, ("multiply", "forward_quantity")):
            args = {"path": path, "variant": variant}
            actions.append(("propose_edit", args))
            rows.append(args)
        actions.append(("preview_changes", {}))
        rows.append({"diff": "--- a/src/pricing.py\n+++ b/src/pricing.py\n", "change_id": "x"})
        with self.assertRaisesRegex(AstraError, "unexpected_diff"):
            _review(actions, rows)

    def test_final_answer_needs_fresh_test_disk_and_dispatch_evidence(self):
        with ChangeManager("quantity") as manager:
            tools = CheckoutRegistry(manager)
            with MockBackend(handler()) as backend:
                result = run(backend, tools, TASKS["S32"], LIMITS)
            verify("S32", manager, tools, result)
            self.assertEqual(result.context.reused_calls, 0)
            with self.assertRaisesRegex(AstraError, "trajectory_mismatch"):
                verify("S32", manager, tools, replace(result, trace=result.trace[:-1]))
            event = tools.trace.pop()
            with self.assertRaisesRegex(AstraError, "dispatch_mismatch"):
                verify("S32", manager, tools, result)
            tools.trace.append(event)
            manager.tests.reverse()
            with self.assertRaisesRegex(AstraError, "suite_mismatch"):
                verify("S32", manager, tools, result)
            manager.tests.reverse()
            manager.rollback()
            with self.assertRaisesRegex(AstraError, "disk_mismatch"):
                verify("S32", manager, tools, result)

    def test_same_mutable_boundaries_and_separate_limits(self):
        self.assertEqual((LIMITS.steps, LIMITS.calls, LIMITS.seconds, LIMITS.context_bytes),
                         (20, 18, 60, 65536))
        self.assertEqual((Limits().steps, Limits().calls), (8, 12))
        with ChangeManager("quantity") as manager:
            tools = CheckoutRegistry(manager)
            with self.assertRaisesRegex(AstraError, "mutable_checkpoint"):
                drive(Sequence(), tools, "pause", pause_after=1)
            batch = calls(ToolCall("a", "get_change_status", "{}"),
                          ToolCall("b", "rollback_changes", "{}"))
            with self.assertRaisesRegex(AstraError, "mutable_batch"):
                run(Sequence(batch), tools, "batch")
            self.assertFalse(tools.trace)

    def test_crash_only_accepted_after_apply_and_never_restarted(self):
        from astra.process_backend import ProcessBackend
        with patch("astra.multi_coding.ProcessBackend", return_value=ProcessBackend("crash")) as ctor:
            with self.assertRaisesRegex(AstraError, "unexpected_crash"):
                exercise("S38")
            self.assertEqual(ctor.call_count, 1)

    def test_inspection_never_dispatches_writes(self):
        report = exercise("S29")
        self.assertEqual(report["files_written"], [])
        self.assertFalse(report["attempts"])
        self.assertEqual(report["impact"]["source"], sorted(s.PAIR))
        self.assertTrue(report["fixture_removed"])
