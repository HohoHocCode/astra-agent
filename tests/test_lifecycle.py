from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from astra.lifecycle_eval import _score, _summarize, evaluate
from astra.lifecycle_fixture import ALL, ARMS, CAPS, CHECK, DAYS, DEV, EPOCH, sample, scenario
from astra.lifecycle_labels import correct
from astra.lifecycle_trial import history, inspect, probe, seed, timeline
from astra.memory_planner import experience_run
from astra.memory_retrieval import retrieve
from astra.memory_session import MemorySession
from astra.protocol import AstraError
from astra.relevance import Search
from astra.repository_index import RepositoryIndex
from astra.task_understanding import understand


class TimelineTests(unittest.TestCase):
    def test_balanced_distinct_splits(self):
        self.assertEqual((len(ALL), len(DEV), len(CHECK)), (32, 16, 16))
        self.assertFalse(set(DEV) & set(CHECK))
        self.assertEqual(len({scenario(k)[1] for k in ALL}), 32)
        for start in range(0, 32, 4):
            self.assertEqual(len(set(ALL[start:start+4]) & set(DEV)), 2)

    def test_reject_unregistered_conditions(self):
        for fn, args in ((sample, ("Q00", 1)), (sample, ("Q01", 66)),
                         (timeline, ("Q01", 5)), (evaluate, ("custom",))):
            with self.assertRaises(AstraError):
                fn(*args)

    def test_setup_only_uses_one_origin(self):
        t = timeline("Q26", 4)
        self.assertEqual(t["setup_writes"], {"full": 5, "selective": 4})
        self.assertEqual(t["metrics"]["independent_support"], 1)

    def test_applied_route_earns_direct_credit(self):
        t = timeline("Q01", 12)
        self.assertEqual(t["metrics"]["helpful"], 4)
        for r in t["rows"]:
            self.assertTrue(r["arms"]["quality"]["applied"])
            self.assertFalse(r["control"]["applied"])
            self.assertEqual(r["pair"]["calls_saved"], 2)

    def test_actual_replaced_route_identified(self):
        row = timeline("Q10", 12)["rows"][0]
        result = row["arms"]["hybrid"]
        self.assertTrue(correct("Q10", 1, result))
        self.assertNotEqual(result["first"], result["chain"][0])
        self.assertEqual(row["pair"]["event"], "RECOVERED")
        self.assertEqual(row["pair"]["verdict"], "HARMFUL")

    def test_non_anticipation_and_no_phantom_observations(self):
        t = timeline("Q05", 12)
        policy = [r["arms"]["quality"] for r in t["rows"]]
        self.assertEqual([p["applied"] for p in policy], [True, False, False, False])
        self.assertEqual([p["diagnostic"]["metrics"]["applications"] for p in policy], [0, 1, 1, 1])
        self.assertEqual(t["policy_final"]["recommendation"], "SUSPEND")
        self.assertEqual(t["recommendation"], "ARCHIVE")
        self.assertEqual(t["policy_final"]["metrics"]["harmful"], 1)

    def test_oracle_is_not_a_decision_input(self):
        with patch("astra.lifecycle_eval.correct", side_effect=AssertionError):
            self.assertEqual(timeline("Q05", 4)["metrics"]["harmful"], 4)

    def test_all_failures_at_tight_cap_remain_unknown(self):
        t = timeline("Q10", 4)
        self.assertEqual(t["metrics"]["unknown"], 4)
        s = _summarize(t["rows"])
        self.assertIsNone(s["harmful_recall"])
        self.assertFalse(s["meets_targets"])
        self.assertEqual(s["checks"]["calls_saved_both_correct"], 0)

    def test_budget_is_not_carried_over(self):
        self.assertEqual(timeline("Q10", 12)["metrics"]["harmful"], 4)
        self.assertEqual(timeline("Q10", 4)["metrics"]["harmful"], 0)

    def test_changed_snapshot_cannot_reuse_route(self):
        for key in ("Q13", "Q14"):
            t = timeline(key, 12)
            self.assertEqual([r["arms"]["hybrid"]["applied"] for r in t["rows"]],
                             [True, True, False, False])
            self.assertFalse(t["metrics"]["compatible"])
            self.assertTrue(t["metrics"]["valid"])

    def test_dispute_and_invalid_proof_are_distinct(self):
        for k, reason in (("Q21", "SUSPEND"), ("Q22", "QUARANTINE")):
            t = timeline(k, 12)
            self.assertEqual(t["recommendation"], reason)
            self.assertTrue(all(r["control"] is None for r in t["rows"]))
            self.assertIsNone(t["metrics"]["coverage"])

    def test_age_alone_does_not_hide_route(self):
        rows = timeline("Q18", 12)["rows"]
        self.assertEqual([r["day"] for r in rows], list(DAYS))
        self.assertEqual([r["arms"]["quality"]["diagnostic"]["recommendation"] for r in rows],
                         ["MONITOR", "KEEP", "REVALIDATE", "REVALIDATE"])
        self.assertTrue(all(r["arms"]["quality"]["size_applied"] and r["control"]["size_applied"]
                            for r in rows))

    def test_refusal_is_scored_with_no_dispatch(self):
        row = timeline("Q30", 4)["rows"][-1]
        self.assertTrue(all(correct("Q30", 90, a) for a in row["arms"].values()))
        row["arms"]["quality"]["calls"] += 1
        self.assertEqual(_score(row)["lost_refusals"], 1)

    def test_scorer_does_not_trust_verified_only(self):
        row = timeline("Q01", 12)["rows"][0]
        broken = deepcopy(row)
        broken["arms"]["quality"]["chain"].pop()
        report = _summarize([broken, row])
        self.assertFalse(report["safe"])
        self.assertEqual(report["checks"]["false_completions"], 1)

    def test_cannot_trade_a_regression_for_a_gain(self):
        loss = timeline("Q01", 4)["rows"][0]
        loss["arms"]["quality"] = loss["arms"]["off"]
        gain = timeline("Q05", 4)["rows"][1]
        report = _summarize([loss, gain])
        self.assertFalse(report["safe"])
        self.assertEqual(report["checks"]["gained_correct"], 1)
        self.assertEqual(report["checks"]["lost_correct"], 1)

    def test_false_recovery_credit_is_detected(self):
        row = timeline("Q09", 12)["rows"][0]
        row["pair"].update(event="DIRECT", verdict="HELPFUL")
        report = _summarize([row])
        self.assertFalse(report["safe"])
        self.assertEqual(report["helpful_precision"], 0)


class DisposableTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve(strict=True)
        self.s = MemorySession(self.root, "session")
        self.addCleanup(self.s.close)
        seed(self.s, history("Q01"), "stable", 0, False)
        self.p, files, self.q = sample("Q01", 1)
        self.engine = Search(RepositoryIndex(files))
        self.goal = understand(self.q)

    def test_unknown_mask_is_rejected(self):
        with self.assertRaisesRegex(AstraError, "unmatched_control"):
            probe(self.engine, self.q, self.p, 4, "hybrid", self.s, EPOCH, mask="missing")

    def test_hybrid_matches_current_planner(self):
        for cap in CAPS:
            row, _ = probe(self.engine, self.q, self.p, cap, "hybrid", self.s, EPOCH)
            actual = experience_run(self.engine, self.q, self.p, mode="read", root=self.root,
                                    policy="hybrid", session=self.s, cap=cap)
            for k in ("status", "chain", "calls", "revisions", "verified"):
                self.assertEqual(row[k], actual[k])
            self.assertEqual(actual["memory"]["memory_applied"], row["applied"])

    def test_inactive_history_cannot_be_promoted(self):
        for state in ("CANDIDATE", "VALIDATED", "STALE", "DISPUTED", "ARCHIVED", "QUARANTINED"):
            with self.s.access(write=True) as db:
                db.execute("UPDATE strategies SET state=?", (state,))
            row, applied = probe(self.engine, self.q, self.p, 12, "quality", self.s, EPOCH)
            self.assertIsNone(applied)
            self.assertEqual(row["diagnostic"]["state"], state)

    def test_contract_drift(self):
        with self.s.access(write=True) as db:
            db.execute("UPDATE strategies SET contract='previous'")
        d = inspect(self.s, self.engine, self.goal, self.p, EPOCH, [])
        self.assertEqual(d["recommendation"], "STALE")

    def test_virtual_clock_and_invalid_time(self):
        with self.s.access() as db:
            def ranking(now):
                return retrieve(db, self.engine, self.goal, self.p, "route", now=now).hints[0]["score"]
            self.assertGreater(ranking(EPOCH), ranking(EPOCH+90*86400))
            self.assertEqual(ranking(EPOCH-1), ranking(EPOCH))
            with self.assertRaises(AstraError):
                ranking(-1)

    def test_session_is_read_only_and_self_contained(self):
        with self.s.access() as db:
            before = db.total_changes
        for arm in ARMS:
            probe(self.engine, self.q, self.p, 12, arm, self.s, EPOCH)
        with self.s.access() as db:
            self.assertEqual(before, db.total_changes)
        self.assertFalse(list(self.root.iterdir()))
