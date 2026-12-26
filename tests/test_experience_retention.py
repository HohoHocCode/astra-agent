"""Checks for batch retention diagnostics on development traces."""
from dataclasses import replace
import json
import unittest

from astra.experience_retention import ARMS, DAY, _history, _project, retention
from astra.memory_schema import MAX_DB
from astra.protocol import AstraError
from astra.storage_policy import retain


class TestRetentionProjection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events = _history()

    def test_unknown_projection_is_rejected(self):
        with self.assertRaisesRegex(AstraError, "invalid_retention_policy"):
            _project(self.events, "delete")

    def test_age_includes_cutoff_day(self):
        self.assertEqual(_project(self.events, "age"), self.events[4:])
        self.assertEqual(self.events[4].created, 60 * DAY)

    def test_all_important_events_survive(self):
        protected = tuple(e for e in self.events if retain(e))
        self.assertEqual(len(protected), 6)
        for policy in ("selective", "quality", "conservative"):
            self.assertEqual(tuple(e for e in _project(self.events, policy) if retain(e)), protected)

    def test_changed_call_cost_keeps_another_example(self):
        first, second, third = self.events[2:5]
        second = replace(second, calls=first.calls - 1)
        self.assertEqual(_project((first, second, third), "quality"), (first, second))

    def test_different_origins_are_kept_apart(self):
        first, second = self.events[2:4]
        second = replace(second, goal=self.events[0].goal)
        self.assertNotEqual(first.origin, second.origin)
        self.assertEqual(_project((first, second), "quality"), (first, second))

    def test_conservative_bookends_preserve_order(self):
        ordinary = self.events[2:6]
        self.assertEqual(_project(ordinary, "conservative"), (ordinary[0], ordinary[-1]))
        self.assertEqual(_project(ordinary[:1], "conservative"), ordinary[:1])


class TestRetentionReport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = retention()
        cls.arms = cls.result["arms"]

    def test_summary_covers_all_arms(self):
        self.assertTrue(self.result["verified"] and self.result["temporary"] and self.result["dry_run"])
        self.assertFalse(self.result["model_loaded"])
        self.assertEqual(tuple(self.arms), ARMS)
        self.assertEqual(self.result["trials"], 5)
        self.assertEqual(self.result["events"], 10)
        self.assertNotIn("inventory", json.dumps(self.result))

    def test_cost_and_audit_totals(self):
        for p, omissions in zip(ARMS, (0, 4, 4, 3, 2), strict=True):
            row = self.arms[p]
            self.assertEqual(row["audit_gaps"], omissions)
            self.assertEqual(row["writes"] + omissions, self.result["events"])
            self.assertTrue(0 < row["sqlite_bytes"] <= MAX_DB)
            self.assertGreater(row["logical_bytes"], 0)
            for kind in ("write", "read"):
                self.assertGreaterEqual(row[kind]["p95_ms"], row[kind]["p50_ms"])

    def test_age_loses_a_proven_route(self):
        age = self.arms["age"]
        self.assertEqual(age["critical_omissions"], 2)
        self.assertEqual(age["evidence_lost"], 1)
        self.assertEqual(age["useful_lost"], 1)
        self.assertEqual(age["old_route_calls"], self.result["unassisted_calls"])
        self.assertFalse(age["meets_targets"] or age["protected_equal"])

    def test_candidates_preserve_failure_lineage_and_proof(self):
        self.assertTrue(self.result["safe"] and self.result["meets_targets"])
        for p in self.result["candidates"]:
            row = self.arms[p]
            self.assertTrue(row["dispute_traceable"] and row["repeat_recognized"])
            self.assertTrue(row["protected_equal"] and row["meets_targets"])
            self.assertEqual(row["evidence_lost"] + row["critical_omissions"], 0)
            self.assertLess(row["old_route_calls"], self.result["unassisted_calls"])
            self.assertLess(row["logical_bytes"], self.arms["full"]["logical_bytes"])
            self.assertGreaterEqual(row["ordinary_reduction"], .25)
