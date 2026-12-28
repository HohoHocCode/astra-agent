"""Synthetic controls for a public second attempt. Never read cached exercises."""
import unittest
from unittest.mock import patch

from astra import feedback
from astra.protocol import AstraError, Message, Request
from astra.public_pilot import Prompt


class FeedbackTests(unittest.TestCase):
    def test_test_names_are_checked_against_the_upstream_suite(self):
        grades = [dict(key="sample", counts=[2, 1, 0, 0, 0, 0], ok=False,
                       failed=["test_empty"])]
        tests = {"sample": "    def test_empty(self): pass"}
        with patch("astra.polyglot.CASES", {"sample": 2}):
            self.assertEqual(feedback.validate(grades, tests)["sample"]["failed"], ["test_empty"])
            for delta in (dict(failed=["test_other"]), dict(failed=["traceback"]),
                          dict(counts=[2, 0, 0, 0, 0, 0]), dict(counts=None), dict(ok=True)):
                with self.assertRaises(AstraError):
                    feedback.validate([{**grades[0], **delta}], tests)

    def test_arms_share_history_and_never_send_hidden_fields(self):
        item = Prompt("abc", Request((Message("system", "write code"), Message("user", "implement")),
                                     max_tokens=128))
        diag = dict(counts=[3, 0, 1, 0, 0, 0], failed=["test_a"], secret="unrelated")
        a, b = (feedback.second(item, "pass", diag, mode).request for mode in ("notice", "feedback"))
        self.assertEqual(a.messages[:-1], b.messages[:-1])
        self.assertEqual(a.max_tokens, b.max_tokens)
        self.assertEqual(a.max_tokens, item.request.max_tokens)
        self.assertNotIn("test_a", a.messages[-1].content)
        self.assertIn("test_a", b.messages[-1].content)
        self.assertNotIn("unrelated", str(b.wire(True)))
        self.assertEqual(b.tools, ())

    def test_never_retry_a_passing_or_unregistered_exercise(self):
        with patch("astra.feedback.notes", return_value=({"x": "pass"}, {})):
            with self.assertRaisesRegex(AstraError, "revision_scope"):
                feedback.examples([], "feedback", ["x"])
        with self.assertRaises(AstraError):
            feedback.base(["readonly-123.jsonl"])

    def test_grading_cannot_mix_arms_or_omit_first_failures(self):
        functions = {"x": 1, "y": 2}
        def row(key, mode):
            return (None, [dict(case=key, rows=[{}], result=dict(
                mode=mode, prediction="pass", originals=["public-id"]))], None)
        records = {"revise-a": row("x", "feedback"), "revise-b": row("y", "notice")}
        with (patch("astra.polyglot.CASES", functions),
              patch("astra.feedback.read_run", side_effect=records.__getitem__),
              patch("astra.feedback.notes", return_value=({}, functions))):
            with self.assertRaisesRegex(AstraError, "mixed_revisions"):
                feedback.score(list(records))
            with self.assertRaisesRegex(AstraError, "revision_coverage"):
                feedback.score(["revise-a"])
            with self.assertRaisesRegex(AstraError, "revision_record"):
                feedback.score(["revise-a", "revise-a"])


class ReadingTests(unittest.TestCase):
    source = """import unittest
class Contract(unittest.TestCase):
    def test_z(self):
        self.assertEqual(f(1), 2)
    def test_a(self):
        self.assertEqual(f(2), 4)
    def test_b(self):
        self.assertEqual(f(3), 6)
    def setup_helper(self):
        return 'helper'
"""

    def test_no_unshown_methods_or_other_failures_in_input(self):
        item = Prompt("x", Request((Message("system", "code"), Message("user", "task"))))
        diag = dict(counts=[3, 0, 1, 0, 0, 0], failed=["test_other"])
        with (patch.object(feedback, "source_tests", return_value={"x": self.source}),
              patch("astra.polyglot.CASES", {"x": 3})):
            variants = [feedback.second(item, "pass", diag, k).request
                        for k in ("notice", *feedback.SPLITS)]
        control = variants[0]
        for r in variants[1:]:
            self.assertEqual(r.messages[:-1], control.messages[:-1])
            self.assertTrue(r.messages[-1].content.startswith(control.messages[-1].content))
            self.assertNotIn("test_other", r.messages[-1].content)
            self.assertNotIn("helper", r.messages[-1].content)
        a, b = (r.messages[-1].content for r in variants[1:])
        self.assertIn("test_a", a)
        self.assertIn("test_z", a)
        self.assertNotIn("test_b", a)
        self.assertIn("test_b", b)
        self.assertNotIn("test_a", b)
        self.assertNotIn("test_z", b)

    def test_fail_closed_on_missing_counts_or_duplicate_names(self):
        for counts, failed in ((None, []), ([3, 2, 0, 0, 0, 0], ["a", "a"]),
                               ([3, 0, 0, 1, 0, 0], []), ([2, 1, 0, 0, 0, 0], ["a"])):
            self.assertIsNone(feedback.missed("x", {"x": dict(counts=counts, failed=failed)},
                                              {"a", "b", "c"}))
        self.assertIsNone(feedback.split_metrics({"a"}, set(), None))
        with patch("astra.polyglot.CASES", {"x": 3}):
            with self.assertRaisesRegex(AstraError, "exercise_methods"):
                feedback.methods("x", self.source.replace("test_b", "test_a"))

    def test_redraft_only_removes_the_previous_implementation(self):
        item = Prompt("x", Request((Message("system", "code"), Message("user", "task"))))
        with (patch.object(feedback, "source_tests", return_value={"x": self.source}),
              patch("astra.polyglot.CASES", {"x": 3})):
            for left, right in zip(feedback.SPLITS, feedback.FRESH, strict=True):
                a, b = (feedback.second(item, "original", {}, mode).request.wire(True)
                        for mode in (left, right))
                old, new = (row["messages"].pop(-2) for row in (a, b))
                self.assertEqual(a, b)
                self.assertEqual(old, dict(role="assistant", content="original"))
                self.assertEqual(new, dict(role="assistant", content="# Prior submission omitted."))

    def test_contrast_reports_exposed_and_unexposed_regressions(self):
        def batch(mode):
            return (["original"], mode, {"x": ""}, {"x": {}}, {"x": mode})

        def report(failed):
            return dict(results=[dict(key="x", ok=not failed, failed=failed,
                                      counts=[3, len(failed), 0, 0, 0, 0])])

        with (patch("astra.polyglot.CASES", {"x": 3}),
              patch.object(feedback, "source_tests", return_value={"x": self.source}),
              patch.object(feedback, "revisions", side_effect=batch),
              patch("astra.polyglot.grade", side_effect=[
                  report(["test_a", "test_z"]), report(["test_b"]), report([])]) as guest):
            with self.assertRaisesRegex(AstraError, "revision_pair"):
                feedback.contrast("notice", "tests_b", "tests_a")
            guest.assert_not_called()
            result = feedback.contrast("notice", "tests_a", "tests_b")["results"]
        self.assertEqual(result["tests_a"][0]["visible"]["gains"], 2)
        self.assertEqual(result["tests_a"][0]["unshown"]["losses"], 1)
        self.assertEqual(result["tests_b"][0]["unshown"]["gains"], 2)
        self.assertTrue(result["tests_b"][0]["revised"])

    def test_redraft_compares_only_matching_exposures(self):
        def batch(mode):
            return (["original"], mode, {"x": ""}, {"x": {}}, {"x": mode})

        def report(failed):
            return dict(results=[dict(key="x", ok=not failed, failed=failed,
                                      counts=[3, len(failed), 0, 0, 0, 0])])

        with (patch("astra.polyglot.CASES", {"x": 3}),
              patch.object(feedback, "source_tests", return_value={"x": self.source}),
              patch.object(feedback, "revisions", side_effect=batch),
              patch("astra.polyglot.grade", side_effect=[
                  report(["test_b"]), report([]), report([]), report(["test_a"])]) as guest):
            with self.assertRaisesRegex(AstraError, "revision_pair"):
                feedback.redraft("tests_a", "tests_b", "fresh_b", "fresh_a")
            guest.assert_not_called()
            out = feedback.redraft("tests_a", "tests_b", "fresh_a", "fresh_b")["results"]
        self.assertEqual(out["fresh_a"][0]["unshown"]["gains"], 1)
        self.assertEqual(out["fresh_b"][0]["unshown"]["losses"], 1)
        self.assertTrue(out["fresh_b"][0]["prior"])
        self.assertFalse(out["fresh_b"][0]["revised"])
