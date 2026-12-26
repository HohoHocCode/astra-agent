"""Exercise decisions with invented scores, independently of the Y projects."""
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from astra.generalization_decision import evaluate
from astra.protocol import AstraError


DEV = ("red1", "blue1")
CHECK = ("red2", "red3", "blue2", "blue3")
ALL = DEV + CHECK
REGISTRY = SimpleNamespace(ALL=ALL, DEV=DEV, CHECK=CHECK, family=lambda k: k[:-1])
ARMS = ("stateless", "hybrid", "index", "candidate", "original_only", "hint_only")


def grid(keys=ALL):
    return [dict(key=key, history=history, cap=cap, order=order, arm=arm,
                 status="completed", correct=True, refusal=False, applied=arm != "stateless",
                 calls=3, revisions=0, first="start", chain=["start", "end"],
                 ms=float(1 + order), index_checks=0, helpful=False, protected=True, proof_ok=True)
            for history in ("controlled", "learned") for key in keys
            for cap in (4, 12) for order in (0, 1) for arm in ARMS]


def edit(rows, key, arm, *, history="learned", cap=4, **fields):
    for row in rows:
        if (row["key"], row["history"], row["cap"], row["arm"]) == (key, history, cap, arm):
            row.update(fields)


def gain(rows, *keys, history="learned"):
    for key in keys:
        for arm in ("hybrid", "index"):
            edit(rows, key, arm, history=history, correct=False, chain=[], first="dead",
                 calls=4, status="budget_exhausted")
        edit(rows, key, "candidate", history=history, applied=False)


class Decisions(unittest.TestCase):
    def setUp(self):
        fake = patch.dict("sys.modules", {"astra.generalization_fixture": REGISTRY})
        fake.start()
        self.addCleanup(fake.stop)
        self.rows = grid()

    def test_two_learned_families(self):
        gain(self.rows, "red2", "blue2")
        result = evaluate(self.rows, ALL)
        self.assertEqual(result["verdict"], "GENERALIZATION_SUPPORTED")
        self.assertEqual(result["learned_check_gains"], 2)
        self.assertEqual(result["learned_gain_families"], ["blue", "red"])

    def test_same_family_is_limited(self):
        gain(self.rows, "red2", "red3")
        result = evaluate(self.rows, ALL)
        self.assertEqual(result["verdict"], "LIMITED_GENERALIZATION")
        self.assertEqual(result["learned_gain_families"], ["red"])

    def test_controlled_evidence_cannot_supply_second_family(self):
        gain(self.rows, "red2")
        gain(self.rows, "blue2", history="controlled")
        self.assertEqual(evaluate(self.rows, ALL)["verdict"], "LIMITED_GENERALIZATION")

    def test_stress_only(self):
        gain(self.rows, "red2", "blue3", history="controlled")
        result = evaluate(self.rows, ALL)
        self.assertEqual(result["verdict"], "STRESS_ONLY")
        self.assertEqual(result["controlled_check_gains"], 2)
        self.assertEqual(result["learned_check_gains"], 0)

    def test_development_alone_cannot_qualify(self):
        rows = grid(DEV)
        gain(rows, *DEV)
        result = evaluate(rows, DEV)
        self.assertEqual(result["verdict"], "INCONCLUSIVE")
        self.assertNotIn("check", result["histories"]["learned"])
        self.assertEqual(result["gap_pp"], {})

    def test_dev_gains_do_not_transfer(self):
        gain(self.rows, *DEV)
        result = evaluate(self.rows, ALL)
        self.assertEqual(result["verdict"], "INCONCLUSIVE")
        self.assertEqual(result["gap_pp"]["learned"]["4"]["hybrid"], -100)
        self.assertEqual(result["gap_pp"]["learned"]["4"]["candidate"], 0)

    def test_untouched_grid_unique_counts_and_roles(self):
        original = json.dumps(self.rows)
        result = evaluate(self.rows, ALL)
        self.assertEqual(result["verdict"], "INCONCLUSIVE")
        self.assertEqual(original, json.dumps(self.rows))
        summary = result["histories"]["controlled"]["all"]
        self.assertEqual(set(summary["methods"]), set(ARMS))
        self.assertEqual(summary["pairs"], 2 * len(ALL))
        for arm in ARMS:
            metrics = summary["by_cap"]["4"]["methods"][arm]
            self.assertEqual(metrics["runs"], 2 * len(ALL))
            self.assertEqual(metrics["correct"], len(ALL))

    def test_ablation_loss_recorded_without_changing_x01_verdict(self):
        edit(self.rows, "red2", "original_only", first="dead", applied=False, correct=False,
             chain=[], status="budget_exhausted", calls=4, index_checks=1)
        edit(self.rows, "red2", "hybrid", helpful=True)
        result = evaluate(self.rows, ALL)
        self.assertEqual(result["verdict"], "INCONCLUSIVE")
        cap = result["histories"]["learned"]["check"]["by_cap"]["4"]
        self.assertEqual(cap["ablation"]["original_only"],
                         dict(accuracy=.75, lost_correct=1, first_changed=1, suppressed=1,
                              helpful_suppressed=1))
        self.assertEqual(cap["methods"]["original_only"]["measured_index_checks"], 2)
        self.assertEqual(cap["ablation"]["hint_only"]["accuracy"], 1)

    def test_controlled_loss_overrides_learned_gains(self):
        gain(self.rows, "red2", "blue2")
        edit(self.rows, "red1", "candidate", history="controlled", correct=False, chain=[],
             status="budget_exhausted")
        self.assertEqual(evaluate(self.rows, ALL)["verdict"], "REGRESSION")

    def test_cap_twelve_change_blocks_transfer(self):
        gain(self.rows, "red2", "blue2")
        edit(self.rows, "red3", "candidate", cap=12, first="different")
        self.assertEqual(evaluate(self.rows, ALL)["verdict"], "REGRESSION")

    def test_calls_on_dev_cannot_offset_check_cost(self):
        edit(self.rows, "red1", "candidate", calls=2)
        edit(self.rows, "red2", "candidate", calls=4)
        result = evaluate(self.rows, ALL)
        self.assertEqual(result["histories"]["learned"]["all"]["calls_saved_both_correct"], 0)
        self.assertEqual(result["verdict"], "REGRESSION")

    def test_suppressed_helpful_route_even_with_correct_answer(self):
        edit(self.rows, "red2", "hybrid", helpful=True)
        edit(self.rows, "red2", "candidate", applied=False)
        self.assertEqual(evaluate(self.rows, ALL)["verdict"], "REGRESSION")

    def test_check_only_is_not_registered(self):
        with self.assertRaisesRegex(AstraError, "invalid_generalization_keys"):
            evaluate(grid(CHECK), CHECK)

    def test_missing_history(self):
        with self.assertRaisesRegex(AstraError, "incomplete_trial"):
            evaluate([r for r in self.rows if r["history"] == "learned"], ALL)

    def test_extra_arm_cannot_replace_a_cell(self):
        self.rows[-1]["arm"] = "extra"
        with self.assertRaisesRegex(AstraError, "invalid_trial_cell"):
            evaluate(self.rows, ALL)

    def test_duplicate_in_single_edge_arm(self):
        self.rows[-1] = self.rows[-7].copy()
        with self.assertRaisesRegex(AstraError, "duplicate_trial_cell"):
            evaluate(self.rows, ALL)

    def test_proof_failure_invalidates_whole_grid(self):
        self.rows[-1]["proof_ok"] = False
        with self.assertRaisesRegex(AstraError, "invalid_generalization_proof"):
            evaluate(self.rows, ALL)

    def test_instability_in_ablation(self):
        self.rows[-1]["calls"] = 4
        with self.assertRaisesRegex(AstraError, "trial_order_mismatch"):
            evaluate(self.rows, ALL)

    def test_cross_history_stateless_parity_except_time(self):
        edit(self.rows, "blue2", "stateless", ms=8.0)
        self.assertEqual(evaluate(self.rows, ALL)["verdict"], "INCONCLUSIVE")
        edit(self.rows, "blue2", "stateless", calls=4)
        with self.assertRaisesRegex(AstraError, "stateless_history_mismatch"):
            evaluate(self.rows, ALL)
