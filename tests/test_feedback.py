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
        a, b = (feedback.second(item, "pass", diag, mode).request for mode in feedback.MODES)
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
