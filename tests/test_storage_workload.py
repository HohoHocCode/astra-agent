"""Exercise matched accounting independently of the 5,120-probe check split."""
from dataclasses import replace
import unittest
from unittest.mock import patch

from astra.experience_fixture import DEV
from astra.experience_workload import _schedule
from astra.protocol import AstraError
from astra.storage_policy import _observations, retain, selective
from astra.storage_workload import (_paired, _savings, _summarize, session_demo,
                                    storage_workload, trial)


def row(clock=10, calls=5, storage="session"):
    return {"calls": calls, "total_ms": clock, "storage": storage, "memory_ms": 1,
            "read_ms": 0, "write_ms": 1, "commit_ms": 1, "connection_opens": 1,
            "connection_closes": 1, "commits": 2, "rollbacks": 0, "stored": 1,
            "signature": ((True, calls),), "correct": 1, "lookups": 1,
            "revisions": 0, "candidate_reordered": 0, "tasks": 1, "database_bytes": 65536}


class StorageExperimentTests(unittest.TestCase):
    def test_paired_deltas_are_not_marginal_medians(self):
        a = [row(t) for t in (11, 12, 100)]
        b = [row(t) for t in (10, 50, 90)]
        result = _paired(a, b)
        self.assertEqual(result["p50_ms"], 1)
        self.assertEqual(result["wins"], 1)

    def test_latency_to_tie(self):
        result = _paired([row(13, 4)], [row(10, 6)])
        self.assertEqual(result["extra_ms_per_avoided_call_to_tie"], 1.5)
        self.assertIsNone(_paired([row()], [row()])["extra_ms_per_avoided_call_to_tie"])

    def test_zero_denominator(self):
        self.assertIsNone(_savings([row()], [row(0)], "total_ms"))

    def test_threshold_does_not_round_up(self):
        a, b = row(85.000001), row(100)
        b.update(connection_opens=10, memory_ms=10)
        self.assertFalse(_summarize([a], [b], [b])["meets_targets"])
        a["total_ms"] = 85
        self.assertTrue(_summarize([a], [b], [b])["meets_targets"])

    def test_mismatched_outcome_rejected(self):
        with self.assertRaisesRegex(AstraError, "storage_parity"):
            _summarize([row()], [row(calls=6)], [row()])

    def test_unstable_trials_rejected(self):
        with self.assertRaisesRegex(AstraError, "unstable_storage_result"):
            _summarize([row(), row(calls=4)], [row()], [row()])

    def test_bad_inputs(self):
        with self.assertRaisesRegex(AstraError, "invalid_storage"):
            session_demo("external")
        with self.assertRaisesRegex(AstraError, "unknown_split"):
            storage_workload("all")
        with self.assertRaisesRegex(AstraError, "invalid_workload"):
            trial(DEV[:2], "session")

    def test_rotation_balance_and_unstable_clock_allowed(self):
        seen = []
        def simulate(schedule, method):
            seen.append(method)
            return {**row(len(seen), storage=method), "correct": len(schedule)}
        with patch("astra.storage_workload.trial", side_effect=simulate):
            self.assertEqual(storage_workload("dev")["comparisons"], 1024)
        self.assertEqual(len(seen), 64)
        for block in range(0, 64, 16):
            for position in range(4):
                self.assertEqual(len(set(seen[block+position:block+16:4])), 4)

    def test_failed_quality_not_timed_as_win(self):
        with patch("astra.storage_workload.trial", return_value=row()):
            with self.assertRaisesRegex(AstraError, "storage_quality"):
                storage_workload("dev")

    def test_stateless_has_no_connection(self):
        r = trial(_schedule(DEV, 25), "stateless")
        self.assertEqual((r["database_bytes"], r["connection_opens"], r["stored"]), (0, 0, 0))

    def test_session_diagnostics(self):
        r = session_demo("session")
        self.assertTrue(r["temporary"] and r["cleanup_verified"])
        self.assertEqual(r["connection_opens"], 1)
        self.assertEqual(r["stored"], r["episodes"])
        self.assertGreater(r["active_strategies"], 0)
        self.assertNotIn("signature", r)

    def test_off_mode(self):
        r = session_demo("off")
        self.assertEqual((r["episodes"], r["lookups"], r["active_strategies"]), (0, 0, 0))


class SelectiveAdmissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.events = _observations()

    def test_no_op_only(self):
        self.assertEqual(sum(map(retain, self.events)), 4)
        self.assertFalse(retain(self.events[0]))

    def test_any_failure_preserved(self):
        event = self.events[0]
        self.assertTrue(retain(replace(event, failures=self.events[-1].failures)))
        self.assertTrue(retain(replace(event, outcome="budget_exhausted")))

    def test_usage_and_revisions_preserved(self):
        event = self.events[0]
        self.assertTrue(retain(replace(event, revisions=1)))
        self.assertTrue(retain(replace(event, usage=self.events[-1].usage)))

    def test_same_origin_does_not_erase_failure(self):
        self.assertEqual(self.events[4].origin, self.events[5].origin)
        self.assertTrue(retain(self.events[4]) and retain(self.events[5]))

    def test_semantic_effects_preserved(self):
        report = selective()
        self.assertEqual((report["arms"]["all"]["writes"], report["arms"]["selective"]["writes"]), (8, 4))
        self.assertTrue(report["history_effects_equal"])
        self.assertEqual((report["disputed"], report["usage"], report["evidence_origins"]), (1, 2, 1))
