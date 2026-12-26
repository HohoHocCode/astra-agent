"""Transfer decision tests on an invented registry and invented observations."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from astra.protocol import AstraError
from astra.recovery_transfer_decision import evaluate


DEV = ("pine0", "elm0", "birch0", "fog0")
CHECK = ("pine1", "pine2", "pine3", "elm1", "elm2", "birch1", "fog1", "fog2")
ALL = DEV + CHECK
REGISTRY = SimpleNamespace(DEV=DEV, CHECK=CHECK, ALL=ALL, family=lambda k: k[:-1],
                           group=lambda k: "stress" if k.startswith("fog") else "mixed")
ARMS = ("adaptive", "shallow", "budget", "index", "r01")
TARGET = ("pine1", "pine2", "elm1")


def grade(rows, keys=ALL):
    with patch.dict("sys.modules", {"astra.recovery_transfer_fixture": REGISTRY}):
        return evaluate(rows, keys)


def grid(keys=ALL):
    return [dict(key=k, cap=cap, order=order, arm=arm, correct=True, refusal=False,
                 status="completed", reason=None, calls={4: 4, 6: 5, 12: 6}[cap], revisions=0,
                 first="start", chain=["start", "end"], ms=float(order + 1),
                 index_checks=2 if cap > 4 and arm in ("index", "r01") else 0,
                 proof_ok=True, protected=True, signature="route", context_bytes=400,
                 evidence_bytes=120)
            for k in keys for cap in (4, 6, 12) for arm in ARMS for order in (0, 1)]


def edit(rows, key, arms=("r01",), cap=12, **fields):
    for row in rows:
        if row["key"] == key and row["cap"] == cap and row["arm"] in arms:
            row.update(fields)


def miss(rows, key, arms, cap=12):
    edit(rows, key, arms, cap, correct=False, status="no_progress", reason="NO_PROGRESS")


def gains(rows, keys=TARGET, cap=12):
    for key in keys:
        miss(rows, key, ("adaptive", "index", "shallow", "budget"), cap)


class TransferDecisionTests(unittest.TestCase):
    def test_dev_cannot_support_transfer(self):
        rows = grid(DEV)
        gains(rows, DEV)
        result = grade(rows, DEV)
        self.assertEqual(result["verdict"], "INCONCLUSIVE")
        self.assertEqual(set(result["splits"]), {"all", "dev", "mixed_dev", "stress_dev"})
        self.assertEqual(result["mixed_gains_12"], 0)
        self.assertEqual(result["gain_families"], [])
        for arm in ("shallow", "budget"):
            self.assertEqual(result["head_to_head"][arm], dict(wins=0, losses=0, ties=0))

    def test_full_split_sizes_and_timed_orders(self):
        result = grade(grid())
        self.assertEqual(result["verdict"], "INCONCLUSIVE")
        sizes = dict(all=12, dev=4, mixed_dev=3, stress_dev=1,
                     check=8, mixed_check=6, stress_check=2)
        self.assertEqual(set(result["splits"]), set(sizes))
        for name, count in sizes.items():
            split = result["splits"][name]
            self.assertEqual(split["pairs"], count * 3)
            self.assertEqual(split["methods"]["r01"]["runs"], count * 6)
            self.assertEqual(split["by_cap"]["12"]["pairs"], count)

    def test_unregistered_key_sequences(self):
        for keys in (CHECK, ALL[:-1], ALL[::-1], list(DEV)):
            with self.subTest(keys=keys), self.assertRaises(AstraError):
                grade(grid(keys), keys)

    def test_missing_or_duplicate_cell(self):
        rows = grid()
        for broken in (rows[:-1], rows[:-1] + [rows[0]]):
            with self.assertRaises(AstraError):
                grade(broken)

    def test_invalid_measurement_or_proof(self):
        for fields in (dict(ms=float("nan")), dict(proof_ok=False), dict(calls=13),
                       dict(correct=1), dict(extra=True)):
            rows = grid()
            edit(rows, "elm1", **fields)
            with self.subTest(fields=fields), self.assertRaises(AstraError):
                grade(rows)

    def test_order_or_refusal_mismatch(self):
        for fields in (dict(signature="other"), dict(refusal=True)):
            rows = grid()
            rows[-1].update(fields)
            with self.subTest(fields=fields), self.assertRaises(AstraError):
                grade(rows)

    def test_index_parity_and_lookup_count(self):
        for fields in (dict(calls=5), dict(index_checks=0)):
            rows = grid()
            edit(rows, "elm1", ("index",), **fields)
            with self.subTest(fields=fields), self.assertRaises(AstraError):
                grade(rows)

    def test_exact_threshold_with_two_families(self):
        rows = grid()
        gains(rows)
        result = grade(rows)
        self.assertEqual(result["verdict"], "GENERALIZATION_SUPPORTED")
        self.assertEqual(result["mixed_gains_12"], 3)
        self.assertEqual(result["gain_families"], ["elm", "pine"])
        for arm in ("shallow", "budget"):
            self.assertEqual(result["head_to_head"][arm], dict(wins=3, losses=0, ties=3))

    def test_two_gains_across_two_families(self):
        rows = grid()
        gains(rows, ("pine1", "elm1"))
        self.assertEqual(grade(rows)["verdict"], "LIMITED_GENERALIZATION")

    def test_three_gains_in_one_family(self):
        rows = grid()
        gains(rows, ("pine1", "pine2", "pine3"))
        self.assertEqual(grade(rows)["verdict"], "LIMITED_GENERALIZATION")

    def test_six_call_mixed_gains_take_priority_over_stress(self):
        rows = grid()
        gains(rows, cap=6)
        gains(rows, ("fog1",))
        result = grade(rows)
        self.assertEqual(result["mixed_gains_12"], 0)
        self.assertEqual(result["verdict"], "LIMITED_GENERALIZATION")

    def test_stress_gains_at_either_cap(self):
        for cap in (6, 12):
            rows = grid()
            gains(rows, ("fog2",), cap)
            gains(rows, DEV)
            with self.subTest(cap=cap):
                self.assertEqual(grade(rows)["verdict"], "STRESS_ONLY")

    def test_break_even_against_either_control_blocks_support(self):
        for arm in ("shallow", "budget"):
            rows = grid()
            gains(rows)
            for key in ("elm2", "pine3", "birch1"):
                miss(rows, key, tuple(a for a in ARMS if a != arm))
            result = grade(rows)
            with self.subTest(arm=arm):
                self.assertEqual(result["head_to_head"][arm], dict(wins=3, losses=3, ties=0))
                self.assertEqual(result["verdict"], "LIMITED_GENERALIZATION")

    def test_more_losses_than_wins_against_one_control(self):
        rows = grid()
        for key in TARGET:
            miss(rows, key, ("adaptive", "index", "budget"))
        miss(rows, "birch1", ("adaptive", "index", "r01", "budget"))
        result = grade(rows)
        self.assertEqual(result["head_to_head"]["shallow"], dict(wins=0, losses=1, ties=5))
        self.assertEqual(result["head_to_head"]["budget"], dict(wins=3, losses=0, ties=3))
        self.assertEqual(result["verdict"], "LIMITED_GENERALIZATION")

    def test_head_to_head_filters_group_partition_and_cap(self):
        rows = grid()
        gains(rows, DEV)
        gains(rows, ("fog1", "fog2"))
        gains(rows, cap=6)
        miss(rows, "birch1", ARMS)
        result = grade(rows)
        for arm in ("shallow", "budget"):
            self.assertEqual(result["head_to_head"][arm], dict(wins=0, losses=0, ties=6))

    def test_exact_five_percent_pooled_check_savings(self):
        rows = grid()
        for key in TARGET:
            edit(rows, key, calls=4)
        result = grade(rows)
        self.assertEqual(result["splits"]["check"]["baseline_calls_both_correct"], 120)
        self.assertEqual(result["verdict"], "EFFICIENCY_ONLY")

    def test_savings_below_threshold_even_with_dev_savings(self):
        rows = grid()
        edit(rows, "pine1", calls=1)
        edit(rows, "elm0", calls=1)
        self.assertEqual(grade(rows)["verdict"], "INCONCLUSIVE")

    def test_no_jointly_correct_check_pairs(self):
        rows = grid()
        for key in CHECK:
            for cap in (4, 6, 12):
                miss(rows, key, ARMS, cap)
        result = grade(rows)
        self.assertIsNone(result["splits"]["check"]["savings_pct"])
        self.assertEqual(result["verdict"], "INCONCLUSIVE")

    def test_regression_on_dev_alone(self):
        rows = grid(DEV)
        miss(rows, "fog0", ("r01",))
        self.assertEqual(grade(rows, DEV)["verdict"], "REGRESSION")

    def test_regression_overrides_positive_evidence(self):
        for cap, fields in ((4, dict(signature="changed")), (6, dict(protected=False)),
                            (12, dict(correct=False))):
            rows = grid()
            gains(rows)
            edit(rows, "fog0", cap=cap, **fields)
            with self.subTest(cap=cap):
                self.assertEqual(grade(rows)["verdict"], "REGRESSION")

    def test_group_call_increase_hidden_by_other_group(self):
        rows = grid()
        edit(rows, "fog1", calls=7)
        edit(rows, "pine1", calls=5)
        result = grade(rows)
        self.assertFalse(result["splits"]["check"]["regression"])
        self.assertTrue(result["splits"]["stress_check"]["regression"])
        self.assertEqual(result["verdict"], "REGRESSION")

    def test_cap_call_increase_hidden_by_other_cap(self):
        rows = grid()
        edit(rows, "elm1", cap=6, calls=6)
        edit(rows, "elm1", calls=5)
        result = grade(rows)
        self.assertFalse(result["splits"]["mixed_check"]["regression"])
        self.assertTrue(result["splits"]["mixed_check"]["by_cap"]["6"]["regression"])
        self.assertEqual(result["verdict"], "REGRESSION")

    def test_control_regressions_do_not_veto_candidate(self):
        rows = grid()
        gains(rows)
        miss(rows, "fog1", ("budget", "shallow"))
        result = grade(rows)
        self.assertTrue(result["splits"]["check"]["comparisons"]["budget"]["regression"])
        self.assertEqual(result["verdict"], "GENERALIZATION_SUPPORTED")

    def test_stress_gains_cannot_supply_a_second_mixed_family(self):
        rows = grid()
        gains(rows, ("pine1", "pine2", "pine3", "fog1"))
        result = grade(rows)
        self.assertEqual(result["gain_families"], ["pine"])
        self.assertEqual(result["verdict"], "LIMITED_GENERALIZATION")
