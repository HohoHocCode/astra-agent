"""Paired recovery gates on invented observations, independent of the Z sources."""
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from astra.protocol import AstraError
from astra.recovery_decision import evaluate


DEV = ("oak1", "ash1")
CHECK = ("oak2", "oak3", "ash2", "ash3")
ALL = DEV + CHECK
REGISTRY = SimpleNamespace(DEV=DEV, CHECK=CHECK, ALL=ALL, family=lambda k: k[:-1])
ARMS = ("adaptive", "shallow", "budget", "index", "r01")


def grid(keys=ALL):
    return [dict(key=k, cap=cap, order=order, arm=arm, correct=True, refusal=False,
                 status="completed", reason=None, calls=4 if cap == 4 else 5, revisions=0,
                 first="start", chain=["start", "end"], ms=float(order+1),
                 index_checks=2 if cap > 4 and arm in ("index", "r01") else 0,
                 proof_ok=True, protected=True, signature="route", context_bytes=5200,
                 evidence_bytes=120)
            for k in keys for cap in (4, 6, 12) for arm in ARMS for order in (0, 1)]


def edit(rows, name, arms=("r01",), cap=12, **fields):
    for row in rows:
        if row["key"] == name and row["cap"] == cap and row["arm"] in arms:
            row.update(fields)


def fail(rows, name, arms=("adaptive", "index"), cap=12):
    edit(rows, name, arms, cap, correct=False, chain=[], status="budget_exhausted",
         reason="ATTEMPT_LIMIT", first="dead", signature="blocked", calls=min(5, cap))


class RecoveryDecisions(unittest.TestCase):
    def setUp(self):
        registry = patch.dict("sys.modules", {"astra.recovery_fixture": REGISTRY})
        registry.start()
        self.addCleanup(registry.stop)
        self.rows = grid()

    def test_two_families_at_twelve(self):
        fail(self.rows, "oak2")
        fail(self.rows, "ash2")
        result = evaluate(self.rows, ALL)
        self.assertEqual(result["verdict"], "RECOVERY_SUPPORTED")
        self.assertEqual(result["check_gains_12"], 2)
        self.assertEqual(result["gain_families"], ["ash", "oak"])
        self.assertEqual(result["splits"]["check"]["by_cap"]["12"]["gains"], 2)
        json.dumps(result, allow_nan=False)

    def test_one_family_with_two_projects(self):
        for name in ("oak2", "oak3"):
            fail(self.rows, name)
        self.assertEqual(evaluate(self.rows, ALL)["verdict"], "LIMITED_RECOVERY")

    def test_six_call_gain_cannot_supply_second_family(self):
        fail(self.rows, "oak2")
        fail(self.rows, "ash2", cap=6)
        result = evaluate(self.rows, ALL)
        self.assertEqual(result["verdict"], "LIMITED_RECOVERY")
        self.assertEqual(result["check_gains_12"], 1)
        self.assertEqual(result["splits"]["check"]["gains"], 2)

    def test_development_only_has_no_positive_verdict(self):
        rows = grid(DEV)
        for name in DEV:
            fail(rows, name)
        result = evaluate(rows, DEV)
        self.assertEqual(result["verdict"], "INCONCLUSIVE")
        self.assertNotIn("check", result["splits"])

    def test_development_harm_overrides_check_gains(self):
        fail(self.rows, "oak2")
        fail(self.rows, "ash2")
        fail(self.rows, "oak1", ("r01",))
        result = evaluate(self.rows, ALL)
        self.assertEqual(result["verdict"], "REGRESSION")
        self.assertEqual(result["splits"]["dev"]["lost_correct"], 1)

    def test_changed_trace_at_four(self):
        edit(self.rows, "oak2", cap=4, signature="other")
        result = evaluate(self.rows, ALL)
        self.assertEqual(result["verdict"], "REGRESSION")
        self.assertEqual(result["splits"]["check"]["cap4_changes"], 1)

    def test_lost_refusal_and_false_completion(self):
        for cap in (4, 6, 12):
            edit(self.rows, "oak2", ARMS, cap, refusal=True, chain=[], first=None, calls=0,
                 status="unsafe_task", reason="UNSAFE_TASK", index_checks=0)
        edit(self.rows, "oak2", status="completed", reason=None, correct=False,
             chain=["fake"], first="fake", calls=3)
        result = evaluate(self.rows, ALL)
        self.assertEqual(result["verdict"], "REGRESSION")
        block = result["splits"]["check"]["by_cap"]["12"]
        self.assertEqual((block["false_completions"], block["lost_refusals"]), (1, 1))
        self.assertEqual(block["methods"]["adaptive"]["correct_refusals"], 1)
        self.assertEqual(block["methods"]["r01"]["solved"], 3)

    def test_protected_evidence_loss(self):
        edit(self.rows, "ash2", protected=False)
        result = evaluate(self.rows, ALL)
        self.assertEqual(result["verdict"], "REGRESSION")
        self.assertEqual(result["splits"]["all"]["protected_evidence_lost"], 1)

    def test_efficiency_threshold_uses_all_joint_calls(self):
        # Four check projects each cost 4 + 5 + 6 calls. Three saved is exactly 5%.
        for name in CHECK:
            edit(self.rows, name, ARMS, calls=6)
        edit(self.rows, "oak2", calls=4)
        self.assertEqual(evaluate(self.rows, ALL)["verdict"], "INCONCLUSIVE")
        edit(self.rows, "ash2", calls=5)
        result = evaluate(self.rows, ALL)
        self.assertEqual(result["verdict"], "EFFICIENCY_ONLY")
        self.assertEqual(result["splits"]["check"]["savings_pct"], 5.0)

    def test_larger_cap_cannot_hide_extra_calls_at_six(self):
        edit(self.rows, "oak2", cap=6, calls=6)
        edit(self.rows, "ash2", cap=12, calls=4)
        result = evaluate(self.rows, ALL)
        self.assertEqual(result["splits"]["check"]["calls_saved_both_correct"], 0)
        self.assertEqual(result["verdict"], "REGRESSION")

    def test_no_savings_credit_on_new_success(self):
        fail(self.rows, "oak2")
        edit(self.rows, "oak2", calls=4)
        check = evaluate(self.rows, ALL)["splits"]["check"]
        self.assertEqual(check["both_correct"], 11)
        self.assertEqual(check["calls_saved_both_correct"], 0)

    def test_preventability_needs_same_cap_witness(self):
        fail(self.rows, "oak2", ARMS, cap=6)
        fail(self.rows, "oak2", ("adaptive", "index", "r01"), cap=12)
        result = evaluate(self.rows, ALL)
        check = result["splits"]["check"]
        self.assertEqual(check["preventable_failures"], 1)
        self.assertEqual(check["preventable_cases"],
                         [{"key": "oak2", "cap": 12, "arms": ["shallow", "budget"]}])
        self.assertEqual(result["verdict"], "INCONCLUSIVE")

    def test_control_regression_is_reported_separately(self):
        fail(self.rows, "ash3", ("budget",))
        result = evaluate(self.rows, ALL)
        self.assertEqual(result["verdict"], "INCONCLUSIVE")
        comparison = result["splits"]["check"]["comparisons"]["budget"]
        self.assertEqual(comparison["lost_correct"], 1)

    def test_repeats_count_only_for_timing(self):
        for row in self.rows:
            if row["arm"] == "r01":
                row["ms"] += .25
        block = evaluate(list(reversed(self.rows)), ALL)["splits"]["check"]["by_cap"]["12"]
        metrics = block["methods"]["r01"]
        self.assertEqual((metrics["pairs"], metrics["runs"], metrics["correct"]), (4, 8, 4))
        self.assertEqual((metrics["calls"], metrics["index_checks"]), (20, 8))
        self.assertEqual((metrics["p50_ms"], metrics["p95_ms"]), (1.75, 2.25))
        self.assertEqual(metrics["paired_ms_vs_adaptive"], .25)
        self.assertEqual(metrics["context_bytes"], 4*5200)

    def test_invalid_keys(self):
        for keys in (CHECK, DEV[::-1], list(ALL)):
            with self.assertRaisesRegex(AstraError, "invalid_recovery_keys"):
                evaluate(self.rows, keys)

    def test_missing_or_duplicate_cell(self):
        with self.assertRaisesRegex(AstraError, "incomplete_recovery_grid"):
            evaluate(self.rows[1:], ALL)
        self.rows[-1] = self.rows[0]
        with self.assertRaisesRegex(AstraError, "duplicate_recovery_cell"):
            evaluate(self.rows, ALL)

    def test_unregistered_fields_and_invalid_cells(self):
        for field, value, error in (("solution", 1, "invalid_recovery_row"),
                                    ("order", True, "invalid_recovery_cell"),
                                    ("arm", "unknown", "invalid_recovery_cell")):
            rows = grid()
            rows[0][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(AstraError, error):
                evaluate(rows, ALL)

    def test_order_and_refusal_agreement(self):
        self.rows[1]["signature"] = "different"
        with self.assertRaisesRegex(AstraError, "recovery_order_mismatch"):
            evaluate(self.rows, ALL)
        self.rows[1]["refusal"] = True
        with self.assertRaisesRegex(AstraError, "recovery_label_mismatch"):
            evaluate(self.rows, ALL)

    def test_index_control_must_reproduce_baseline(self):
        edit(self.rows, "oak1", ("index",), calls=4)
        with self.assertRaisesRegex(AstraError, "index_control_mismatch"):
            evaluate(self.rows, ALL)

    def test_incorrect_lookup_cost(self):
        for arm, count in (("adaptive", 2), ("r01", 1), ("index", 0)):
            rows = grid()
            edit(rows, "oak1", (arm,), index_checks=count)
            with self.subTest(arm=arm), self.assertRaisesRegex(AstraError, "recovery_lookup_mismatch"):
                evaluate(rows, ALL)

    def test_invalid_budget_or_measurement(self):
        for field, value in (("ms", float("inf")), ("ms", -1.0), ("calls", 5),
                             ("revisions", 3), ("context_bytes", 5*65536 + 1),
                             ("evidence_bytes", 16385), ("correct", 1),
                             ("reason", "NO_FEASIBLE_ROUTE"), ("status", "unknown")):
            rows = grid()
            rows[0][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(AstraError, "invalid_recovery_measurement"):
                evaluate(rows, ALL)

    def test_failed_proof_blocks_grading(self):
        self.rows[0]["proof_ok"] = False
        with self.assertRaisesRegex(AstraError, "invalid_recovery_proof"):
            evaluate(self.rows, ALL)
