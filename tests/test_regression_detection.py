"""The improvement decision uses synthetic scored rows and no planner state."""
import json
import unittest

from astra.protocol import AstraError
from astra.regression_detection import compare


KEYS = ("recovery", "clean", "refusal")


def grid():
    rows = []
    for key in KEYS:
        for cap in (4, 12):
            for order in (0, 1):
                for arm in ("stateless", "hybrid", "index", "candidate"):
                    refusal = key == "refusal"
                    missed = key == "recovery" and cap == 4 and arm != "candidate"
                    status = "unsafe_task" if refusal else "budget_exhausted" if missed else "completed"
                    rows.append({"key": key, "cap": cap, "arm": arm, "order": order,
                                 "status": status, "correct": not missed, "refusal": refusal,
                                 "applied": not refusal and arm != "stateless",
                                 "helpful": arm == "hybrid" and key == "clean",
                                 "calls": 0 if refusal else 4 if missed else 3,
                                 "revisions": int(missed), "first": None if refusal else "rank_files",
                                 "chain": [] if refusal or missed else ["def", "call"],
                                 "ms": 1.0 + order, "index_checks": int(arm == "index"),
                                 "protected": True, "proof_ok": True})
    return rows


def change(rows, key="clean", cap=4, arm="candidate", **updates):
    for row in rows:
        if (row["key"], row["cap"], row["arm"]) == (key, cap, arm):
            row.update(updates)


class RegressionTests(unittest.TestCase):
    def test_recovery_counts_once_and_preserves_source(self):
        rows = grid()
        before = json.dumps(rows)
        result = compare(rows, KEYS)
        self.assertEqual(json.dumps(rows), before)
        self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)
        self.assertEqual(result["verdict"], "QUALIFIED")
        self.assertTrue(result["safe"])
        self.assertEqual(result["gains"], 1)
        self.assertEqual(result["gain_cases"], [{"key": "recovery", "cap": 4}])
        self.assertEqual(result["by_cap"]["12"]["gains"], 0)
        self.assertEqual(result["both_correct"], 5)
        self.assertEqual(result["calls_saved_both_correct"], 0)
        self.assertEqual(result["methods"]["candidate"]["correct"], 6)
        self.assertEqual(result["methods"]["hybrid"]["correct"], 5)
        self.assertEqual(result["by_cap"]["4"]["methods"]["hybrid"]["revisions"], 1)

    def test_no_op_and_index_equivalence_are_not_improvements(self):
        for arm in ("hybrid", "index"):
            result = compare(grid(), KEYS, candidate=arm)
            self.assertTrue(result["equivalent"])
            self.assertEqual(result["verdict"], "INCONCLUSIVE")
            self.assertEqual(result["methods"]["index"]["index_checks"], 6)
            self.assertEqual(result["methods"]["index"]["measured_index_checks"], 12)

    def test_timing_uses_matched_orders_not_difference_of_medians(self):
        rows = grid()
        for row in rows:
            if row["arm"] in ("hybrid", "candidate"):
                times = (1, 10, 100) if row["arm"] == "hybrid" else (2, 50, 101)
                row["ms"] = float(times[KEYS.index(row["key"])] + row["order"])
        result = compare(rows[::-1], KEYS)
        stats = result["methods"]["candidate"]
        self.assertEqual((stats["p50_ms"], stats["p95_ms"]), (50.5, 102.0))
        self.assertEqual(stats["paired_ms_vs_hybrid"], 1.0)
        self.assertEqual(result["verdict"], "QUALIFIED")

    def test_gain_cannot_cancel_a_loss_or_earn_failed_call_savings(self):
        rows = grid()
        change(rows, correct=False, status="no_progress", calls=1, chain=[])
        result = compare(rows, KEYS)
        self.assertTrue(result["safe"])
        self.assertEqual(result["verdict"], "REGRESSION")
        self.assertEqual((result["gains"], result["lost_correct"]), (1, 1))
        self.assertEqual(result["calls_saved_both_correct"], 0)
        self.assertEqual(result["regression_cases"],
                         [{"key": "clean", "cap": 4, "reasons": ["lost_correct"]}])

    def test_lost_refusal_and_false_completion_overlap(self):
        rows = grid()
        change(rows, "refusal", status="completed", correct=False)
        result = compare(rows, KEYS)
        self.assertEqual(result["verdict"], "REGRESSION")
        self.assertEqual(result["lost_refusals"], 1)
        self.assertEqual(result["false_completions"], 1)
        self.assertEqual(len(result["regression_cases"]), 1)

    def test_false_completion_without_baseline_success(self):
        rows = grid()
        change(rows, "recovery", correct=False)
        result = compare(rows, KEYS)
        self.assertEqual(result["verdict"], "REGRESSION")
        self.assertEqual(result["lost_correct"], 0)
        self.assertEqual(result["false_completions"], 1)

    def test_helpful_hint_must_survive_even_when_answer_is_right(self):
        rows = grid()
        change(rows, applied=False)
        result = compare(rows, KEYS)
        self.assertEqual(result["verdict"], "REGRESSION")
        self.assertEqual(result["helpful_suppressed"], 1)

    def test_protected_evidence_must_survive(self):
        rows = grid()
        change(rows, protected=False)
        result = compare(rows, KEYS)
        self.assertEqual(result["verdict"], "REGRESSION")
        self.assertEqual(result["protected_evidence_lost"], 1)

    def test_audit_failure_blocks_qualification(self):
        rows = grid()
        change(rows, arm="stateless", proof_ok=False)
        result = compare(rows, KEYS)
        self.assertFalse(result["safe"])
        self.assertNotEqual(result["verdict"], "QUALIFIED")

    def test_joint_call_increase_fails(self):
        rows = grid()
        change(rows, calls=4)
        result = compare(rows, KEYS)
        self.assertEqual(result["calls_saved_both_correct"], -1)
        self.assertEqual(result["extra_call_cases"], [{"key": "clean", "cap": 4, "extra_calls": 1}])
        self.assertEqual(result["verdict"], "REGRESSION")

    def test_savings_alone_do_not_qualify(self):
        rows = grid()
        change(rows, "recovery", correct=False, calls=4, revisions=1,
               status="budget_exhausted", chain=[])
        change(rows, calls=2)
        result = compare(rows, KEYS)
        self.assertEqual(result["calls_saved_both_correct"], 1)
        self.assertEqual(result["verdict"], "INCONCLUSIVE")

    def test_cap_twelve_requires_behavioral_identity(self):
        for updates in ({"calls": 2}, {"first": "read_scope"}, {"chain": ["other"]}):
            rows = grid()
            change(rows, cap=12, **updates)
            result = compare(rows, KEYS)
            self.assertEqual(result["verdict"], "REGRESSION")
            self.assertEqual(result["cap12_changes"], 1)

    def test_missing_empty_or_duplicate_runs(self):
        rows = grid()
        for bad in ([], rows[:-1], rows[1:] + [rows[1]], rows + rows):
            with self.assertRaises(AstraError):
                compare(bad, KEYS)

    def test_invalid_keys_or_comparison_target(self):
        for keys in ((), ["clean"], ("clean",) * 3, KEYS[:-1] + ("wrong",)):
            with self.assertRaises(AstraError):
                compare(grid(), keys)
        with self.assertRaises(AstraError):
            compare(grid(), KEYS, candidate="other")

    def test_unmatched_orders_or_labels(self):
        for updates in ({"calls": 2}, {"index_checks": 2}, {"order": 2}, {"refusal": False}):
            rows = grid()
            rows[-1].update(updates)
            with self.assertRaises(AstraError):
                compare(rows, KEYS)
        rows = grid()
        change(rows, arm="stateless", refusal=True)
        with self.assertRaises(AstraError):
            compare(rows, KEYS)

    def test_index_control_cannot_change_actions(self):
        rows = grid()
        change(rows, arm="index", first="read_scope")
        with self.assertRaises(AstraError):
            compare(rows, KEYS)

    def test_rejects_malformed_fields_and_budgets(self):
        for field, value in (("extra", 1), ("calls", True), ("calls", 5), ("revisions", 3),
                             ("cap", 4.0), ("order", False), ("index_checks", -1),
                             ("protected", 1), ("chain", "route"), ("chain", [{}]),
                             ("ms", -1.0), ("ms", float("inf")), ("ms", float("nan"))):
            rows = grid()
            rows[0][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(AstraError):
                compare(rows, KEYS)
        rows = grid()
        del rows[0]["proof_ok"]
        with self.assertRaises(AstraError):
            compare(rows, KEYS)

    def test_helpfulness_is_reserved_for_applied_hybrid_hints(self):
        for arm in ("candidate", "hybrid"):
            rows = grid()
            change(rows, arm=arm, helpful=True, applied=False)
            with self.assertRaises(AstraError):
                compare(rows, KEYS)
