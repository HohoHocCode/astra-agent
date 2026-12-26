"""Exercise host reasoning on small examples independent of Check."""
import unittest

from astra.protocol import AstraError
from astra.recovery_transfer_coverage import ratio, summarize
from astra.recovery_transfer_failures import classify, indicators, summarize as failures
from astra.recovery_transfer_metrics import _cost, subset
from astra.recovery_transfer_fixture import DEV
from astra.recovery_transfer_registry import ARMS


def cell(winners=(), changed=False):
    rows, facts = {}, {}
    for arm in ARMS:
        success = arm in winners
        rows[arm] = dict(key="example", cap=6, correct=success, refusal=False,
                         protected=True, calls=6 if success else 5, context_bytes=100,
                         evidence_bytes=50, revisions=1, index_checks=0,
                         status="completed" if success else "budget_exhausted",
                         reason=None if success else "ATTEMPT_LIMIT",
                         signature="winner" if success else "stopped")
        facts[arm] = dict(dead=True, opportunity=True, eligible=True, signal=None,
                          choices=["early" if (changed and arm == "r01") or arm == "shallow"
                                   else "deep"], changed=changed and arm == "r01",
                          indirect=False, middle=False, ambiguous=False,
                          peak=70, reads=3, retries=1, scanned=0, retained=1, discarded=2)
    return rows, facts


def frontier(remaining=3):
    def point(step, prefix, ref, hop):
        return dict(step=step, retained=prefix, next=ref, feasible=True, hop=hop)

    return dict(eligible=True, checks=2, edges=[False, False], chosen="c",
                remaining_calls=remaining, points=[point("a", [], "other", 0),
                point("b", ["a"], "bridge", 1), point("c", ["a", "b"], "leaf", 2)])


class TransferAnalysisTests(unittest.TestCase):
    def test_undefined_precision(self):
        out = summarize([cell()])
        self.assertIsNone(out["precision"])
        self.assertEqual(out["rates"]["interventions"], 0)

    def test_invalid_denominators(self):
        for args in ((-1, 1), (1, 0), (0, -1), (True, 1)):
            with self.assertRaises(AstraError):
                ratio(*args)

    def test_paired_intervention_effect(self):
        out = summarize([cell(("r01",), True), cell(("adaptive",), True), cell((), True)])
        self.assertEqual((out["helpful"], out["harmful"], out["neutral"]), (1, 1, 1))
        self.assertEqual(out["precision"], 1/3)
        self.assertEqual(out["recovered"], 1)

    def test_funnel_must_be_nested(self):
        pair, facts = cell()
        facts["r01"]["dead"] = False
        with self.assertRaises(AstraError):
            summarize([(pair, facts)])

    def test_unexplained_gain(self):
        with self.assertRaises(AstraError):
            summarize([cell(("r01",), False)])

    def test_witness_requires_completed_solution(self):
        pair, facts = cell(("shallow",))
        pair["shallow"]["status"] = "unsafe_task"
        self.assertFalse(classify(pair, facts)["preventable"])

    def test_witness_requires_preservation(self):
        pair, facts = cell(("budget",))
        pair["budget"]["protected"] = False
        self.assertFalse(classify(pair, facts)["witnesses"])

    def test_failure_counts_may_overlap(self):
        info = failures([cell(("shallow",))])
        self.assertEqual(info["count"], 1)
        self.assertEqual(info["cases"][0]["codes"], ["F02", "F06"])

    def test_lost_deep_branch(self):
        pair, facts = cell(("adaptive",), True)
        self.assertIn("F08", classify(pair, facts)["codes"])

    def test_unknown_failure(self):
        pair, facts = cell()
        pair["r01"]["reason"] = "TIME_LIMIT"
        self.assertEqual(classify(pair, facts)["codes"], ["F10"])

    def test_unselected_indirect_route(self):
        out = indicators([frontier()], {"a": "root"}, [["other", "hop", "end"]], None)
        self.assertTrue(out["indirect"])
        self.assertFalse(out["middle"])

    def test_ambiguous_signal(self):
        out = indicators([], {}, [], ("T1", ["one", "two"], 2, 4, None))
        self.assertTrue(out["ambiguous"])

    def test_middle_anchor_has_to_match_live_prefix(self):
        for start in ("root", "other"):
            out = indicators([frontier()], {"a": start}, [["root", "bridge", "end"]], None)
            self.assertEqual(out["middle"], start == "root")

    def test_too_few_calls_for_reference_path(self):
        out = indicators([frontier(2)], {"a": "root"}, [["other", "hop", "end"]], None)
        self.assertFalse(out["indirect"])

    def test_unknown_live_step_rejected(self):
        with self.assertRaises(AstraError):
            indicators([frontier()], {}, [], None)

    def test_new_answer_cost_separate(self):
        costs = _cost([cell(("adaptive", "r01")), cell(("r01",), True)], "r01")
        self.assertEqual(costs["new_correct"]["calls"], 1)
        self.assertEqual(costs["jointly_correct"]["calls"], 0)
        self.assertEqual(costs["peak"], 70)

    def test_dev_subsets_partition_keys(self):
        mixed, stress = [subset(name+"_dev", DEV) for name in ("mixed", "stress")]
        self.assertEqual(set(mixed) | set(stress), set(DEV))
        self.assertFalse(set(mixed) & set(stress))
