from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from astra.experience_extractor import extract
from astra.memory_cases import child, example, probe
from astra.memory_eval import prepare
from astra.memory_fixture import CASES, CHECK, DEV
from astra.memory_labels import EXPECTED
from astra.memory_planner import experience_run
from astra.memory_retrieval import Advice
from astra.memory_store import database, stats
from astra.planning_engine import execute
from astra.protocol import AstraError


class MemoryPlannerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="astra-recall-test-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_partitions(self):
        self.assertEqual((len(DEV), len(CHECK)), (16, 8))
        self.assertEqual(set(CASES), set(EXPECTED))
        self.assertFalse(set(DEV) & set(CHECK))

    def test_off_has_no_disk_access(self):
        with patch("astra.memory_planner.database", side_effect=AssertionError):
            result = probe(self.root, mode="off")
        self.assertEqual(result["calls"], 6)

    def test_empty_read(self):
        report = probe(self.root)
        self.assertEqual(report["memory"]["state"], "EMPTY")
        self.assertFalse((self.root/"local").exists())

    def test_read_no_store_mutation(self):
        probe(self.root, mode="learn")
        path = database(self.root)
        before = path.read_bytes()
        report = probe(self.root)
        self.assertEqual(before, path.read_bytes())
        self.assertEqual((report["calls"], report["revisions"]), (4, 0))

    def test_negative_observation(self):
        r = probe(self.root, "P14", "learn")
        self.assertFalse(r["verified"])
        self.assertTrue(r["memory"]["stored"])
        self.assertEqual((stats(self.root)["active"], stats(self.root)["failures"]), (0, 1))

    def test_no_unsafe_storage(self):
        self.assertEqual(probe(self.root, "P15", "learn")["calls"], 0)
        self.assertFalse(database(self.root).exists())

    def test_different_goal(self):
        probe(self.root, mode="learn")
        r = probe(self.root, "other_goal")
        self.assertEqual(r["memory"]["retrieved"], 0)
        self.assertEqual(r["chain"][0], "parcel.pricing:line_price")

    def test_snapshot_change(self):
        probe(self.root, mode="learn")
        self.assertEqual(probe(self.root, "edited")["memory"]["applied"], [])

    def test_exact_and_related(self):
        probe(self.root, "P12", "learn")
        self.assertEqual(probe(self.root, "subtotal", policy="exact")["memory"]["retrieved"], 0)
        self.assertEqual(probe(self.root, "subtotal")["memory"]["applied"], ["prefer_symbol"])

    def test_stateless(self):
        result = probe(self.root, "P12", policy="stateless")
        self.assertEqual(result["calls"], 5)
        self.assertFalse(database(self.root).exists())

    def test_stateless_no_training(self):
        with self.assertRaisesRegex(AstraError, "invalid_memory_mode"):
            probe(self.root, "P12", mode="learn", policy="stateless")

    def test_cross_process(self):
        child(self.root, "learn")
        child(self.root, "read")
        self.assertEqual(stats(self.root)["episodes"], 1)

    def test_conflict(self):
        prepare(self.root, CASES["M12"])
        self.assertFalse(probe(self.root)["memory"]["retrieved"])

    def test_corrupt_read(self):
        prepare(self.root, CASES["M14"])
        result = probe(self.root)
        self.assertEqual(result["memory"]["state"], "UNAVAILABLE")
        self.assertTrue(result["verified"])

    def test_no_transfer_without_support(self):
        probe(self.root, "P12", "learn")
        self.assertFalse(probe(self.root, "factory")["memory"]["applied"])

    def test_hint_size(self):
        with self.assertRaisesRegex(AstraError, "hint_limit"):
            Advice([{"name": "é"*1100}])

    def test_hint_count(self):
        with self.assertRaisesRegex(AstraError, "hint_limit"):
            Advice([{}]*4)

    def test_fixed_ignores_advice(self):
        probe(self.root, mode="learn")
        engine, query, project = example()
        r = experience_run(engine, query, project, root=self.root, mode="learn", planner="fixed")
        self.assertEqual(r["memory"]["state"], "OFF")
        self.assertEqual(stats(self.root)["episodes"], 1)

    def test_limit_not_extended(self):
        probe(self.root, mode="learn")
        engine, query, project = example()
        r = experience_run(engine, query, project, root=self.root, mode="read", cap=2)
        self.assertEqual((r["status"], r["calls"]), ("budget_exhausted", 2))

    def test_candidate_does_not_bypass_proof(self):
        probe(self.root, mode="learn")
        with patch("astra.planning_engine.corroborate", side_effect=AstraError("invalid_evidence")):
            r = probe(self.root)
        self.assertFalse(r["verified"])
        self.assertEqual(r["chain"], [])

    def test_bad_episode(self):
        engine, query, project = example()
        r = execute(engine, query)
        r["verified"] = False
        with self.assertRaisesRegex(AstraError, "unverified_objective"):
            extract(engine, query, project, r)

    def test_bad_evidence(self):
        engine, query, project = example()
        r = execute(engine, query)
        r["evidence"][0]["start"] = 999
        with self.assertRaisesRegex(AstraError, "invalid_evidence"):
            extract(engine, query, project, r)

    def test_bad_recovery(self):
        engine, query, project = example()
        r = execute(engine, query)
        r["changes"][0]["reason"] = "output_limit"
        with self.assertRaisesRegex(AstraError, "invalid_recovery"):
            extract(engine, query, project, r)

    def test_memory_mode_keeps_answer(self):
        before = probe(self.root, "P13", "learn")
        after = probe(self.root, "P13")
        self.assertEqual(before["chain"], after["chain"])
        self.assertEqual(before["links"], after["links"])
        self.assertLess(after["calls"], before["calls"])
        self.assertEqual(after["revisions"], 0)
