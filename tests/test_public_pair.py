"""Paired-control tests use synthetic ledgers and no WASI runtime."""
import json
import unittest
from unittest.mock import patch

from astra import public_pair
from astra.protocol import AstraError
from astra.public_pilot import IDS


def batch(mode):
    row = dict(prompt=30, cached=10, generated=5, calls=0, prefill_ms=4, decode_ms=3,
               offered=0, accepted=0, visible_s=1, server_ttft_s=1, wall_s=1, total_s=2)
    return [dict(case=k, rows=[dict(row)], result=dict(
        dataset="human_b", mode=mode, ok=True, reason="ungraded", prediction="hidden answer"))
        for k in IDS["human_b"]]


def prepare(name, predictions):
    return [dict(key=key, base=[1], plus=[2], omitted=36 if key == "HumanEval/83" else 0)
            for key in predictions]


def grades(misses):
    return dict(results=[dict(key=k, ok=i not in misses, base=dict(total=1, passed=1),
                              plus=dict(total=1, passed=int(i not in misses)))
                         for i, k in enumerate(IDS["human_b"])])


class PublicPairTests(unittest.TestCase):
    def pair(self, right, scores):
        def read(name):
            return {}, batch("greedy") if name == "public-1" else right, {}

        with patch.object(public_pair, "read_run", side_effect=read), \
                patch.object(public_pair, "prepared", side_effect=prepare), \
                patch.object(public_pair, "run_guest", side_effect=scores) as guest:
            self.guest = guest
            return public_pair.paired("human_b", ["public-1"], ["public-2"])

    def test_losses_are_visible_and_partial_cost_is_separate(self):
        out = self.pair(batch("review"), [grades({0, 4}), grades({1})])
        self.assertEqual(self.guest.call_count, 2)
        self.assertEqual(out["differences"]["helpful"], ["HumanEval/21"])
        self.assertEqual(out["differences"]["harmful"], ["HumanEval/36"])
        self.assertFalse(out["differences"]["repeat_candidate"])
        for mode in ("greedy", "review"):
            arm = out[mode]
            self.assertEqual((arm["passed"], arm["fully_graded"]), (8, 9))
            self.assertIsNone(arm["results"][4]["ok"])
            self.assertEqual(arm["graded_metrics"]["success"], 8)
            self.assertEqual(arm["graded_metrics"]["prompt"], 270)
            self.assertEqual(arm["all_generated_cost"]["prompt"], 300)
        self.assertNotIn("hidden answer", json.dumps(out))

    def test_mixed_missing_and_duplicate_runs_fail_before_grading(self):
        cases = batch("review")
        for bad in (batch("greedy"), cases[1:], cases[::-1], cases + cases[:1]):
            with self.assertRaises(AstraError):
                self.pair(bad, [])
            self.guest.assert_not_called()

    def test_graded_marker_or_changed_key_is_rejected(self):
        items = batch("review")
        items[0]["result"]["reason"] = "passed"
        with self.assertRaisesRegex(AstraError, "pilot_record"):
            self.pair(items, [])
        self.guest.assert_not_called()
        result = grades(set())
        result["results"][1]["key"] = "shift"
        with self.assertRaisesRegex(AstraError, "grade_order"):
            self.pair(batch("review"), [grades(set()), result])
