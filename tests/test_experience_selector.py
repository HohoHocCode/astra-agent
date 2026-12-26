"""Only temporary stores and development examples. No owner writes."""
from argparse import Namespace
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from astra.experience_fixture import sample
from astra.experience_labels import EXPECTED
from astra.memory_cases import example
from astra.memory_planner import experience_run, lookup as real_lookup
from astra.memory_store import connect, database, stats
from astra.planning_report import command
from astra.protocol import AstraError
from astra.relevance import Search
from astra.repository_index import RepositoryIndex


class HybridTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def plan(self, key="E01", mode="read", policy="hybrid", cap=12, planner="adaptive",
             project=None, prior=False):
        name, files, query = sample(key, prior=prior)
        return experience_run(Search(RepositoryIndex(files)), query, project or name, root=self.root,
                              mode=mode, policy=policy, cap=cap, planner=planner)

    def test_off_skips_any_lookup(self):
        with patch("astra.memory_planner.lookup", wraps=real_lookup) as lookup:
            self.assertTrue(self.plan(mode="off")["verified"])
            self.assertEqual(lookup.call_args.args[-1], "off")
        self.assertFalse(database(self.root).exists())

    def test_empty(self):
        m = self.plan()["memory"]
        self.assertEqual((m["state"], m["candidate_count"]), ("EMPTY", 2))
        self.assertFalse(m["memory_applied"])
        self.assertFalse((self.root/"local").exists())

    def test_simple_no_query_or_write(self):
        with patch("astra.memory_planner.lookup", side_effect=AssertionError):
            m = self.plan("E07", mode="learn")["memory"]
        self.assertEqual(m["reason"], "not_traversal")
        self.assertFalse(m["stored"])
        self.assertFalse((self.root/"local").exists())

    def test_single_candidate(self):
        with patch("astra.memory_planner.lookup", side_effect=AssertionError):
            r = experience_run(*example("P13"), root=self.root, mode="learn", policy="hybrid")
        self.assertEqual(r["memory"]["reason"], "single_candidate")
        self.assertTrue(r["verified"] and r["memory"]["size_applied"])

    def test_small_cap(self):
        with patch("astra.memory_planner.lookup", side_effect=AssertionError):
            r = self.plan(cap=3)
        self.assertEqual((r["memory"]["reason"], r["calls"]), ("budget_too_small", 3))
        self.assertFalse(r["verified"])

    def test_fixed(self):
        r = self.plan(mode="learn", planner="fixed", cap=4)
        self.assertEqual(r["memory"]["state"], "OFF")
        self.assertFalse(r["memory"]["stored"])

    def test_static(self):
        r = self.plan(mode="learn", planner="static")
        self.assertEqual(r["memory"]["state"], "OFF")
        self.assertFalse(database(self.root).exists())

    def test_unknown(self):
        engine, _, p = example()
        r = experience_run(engine, "Unknown question", p, root=self.root, mode="learn", policy="hybrid")
        self.assertEqual(r["calls"], 0)
        self.assertFalse(r["memory"]["stored"])

    def test_unsafe(self):
        r = experience_run(*example("P15"), root=self.root, mode="learn", policy="hybrid")
        self.assertEqual(r["status"], "unsafe_task")
        self.assertFalse((self.root/"local").exists())

    def test_recall_reorders_only_start(self):
        a = self.plan(mode="learn")
        b = self.plan()
        self.assertEqual(a["chain"], b["chain"])
        self.assertEqual(b["memory"]["applied"], ["prefer_candidate"])
        self.assertEqual((a["calls"], b["calls"]), (6, 4))
        self.assertEqual(b["observations"][2]["arguments"]["ref"], b["chain"][0])

    def test_fresh_proof(self):
        self.plan(mode="learn")
        r = self.plan()
        self.assertTrue(r["memory"]["evidence_reverified"] and r["links"])
        self.assertEqual({e["ref"] for e in r["evidence"]}, set(EXPECTED["E01"].split()))

    def test_warm_read_preserves_bytes(self):
        self.plan(mode="learn")
        before = database(self.root).read_bytes()
        self.plan()
        self.assertEqual(before, database(self.root).read_bytes())

    def test_learn_records_only_route_usage(self):
        self.plan("E02", mode="learn")
        m = self.plan("E02", mode="learn")["memory"]
        self.assertTrue(m["size_applied"] and m["memory_applied"])
        self.assertEqual(stats(self.root)["memory_usage"], 1)
        self.assertEqual(stats(self.root)["strategies"], 1)

    def test_preflight_is_independent(self):
        r = self.plan("E03")
        self.assertEqual((r["calls"], r["revisions"]), (3, 0))
        self.assertTrue(r["memory"]["size_applied"])
        self.assertEqual(r["memory"]["applied"], [])
        self.assertEqual(r["memory"]["read_ms"], 0)

    def test_route_policy_no_size(self):
        self.plan("E02", mode="learn", policy="general")
        r = self.plan("E02", policy="route")
        self.assertFalse(r["memory"]["stateless_size_check"])
        self.assertEqual(r["memory"]["applied"], ["prefer_candidate"])
        self.assertEqual(r["revisions"], 1)

    def test_route_and_size(self):
        self.plan("E02", mode="learn", policy="general")
        r = self.plan("E02")
        self.assertTrue(r["memory"]["candidate_reordered"] and r["memory"]["size_applied"])
        self.assertTrue(r["verified"])
        self.assertEqual(r["revisions"], 0)

    def test_stale(self):
        self.plan("E04", mode="learn", prior=True)
        r = self.plan("E04")
        self.assertFalse(r["memory"]["memory_applied"])
        self.assertEqual(r["chain"], EXPECTED["E04"].split())

    def test_other_project(self):
        self.plan(mode="learn")
        self.assertFalse(self.plan(project="other")["memory"]["memory_applied"])

    def test_disputed(self):
        self.plan(mode="learn")
        with connect(self.root, write=True) as db:
            db.execute("UPDATE strategies SET state='DISPUTED'")
        self.assertFalse(self.plan()["memory"]["candidate_reordered"])

    def test_broken_database(self):
        path = database(self.root, True)
        path.write_bytes(b"broken")
        r = self.plan("E02", mode="learn")
        self.assertEqual(r["memory"]["state"], "UNAVAILABLE")
        self.assertTrue(r["verified"] and r["memory"]["size_applied"])
        self.assertEqual(path.read_bytes(), b"broken")

    def test_write_failure(self):
        with patch("astra.memory_planner.record", side_effect=OSError):
            r = self.plan(mode="learn")
        self.assertTrue(r["verified"])
        self.assertEqual(r["memory"]["state"], "WRITE_SKIPPED")
        self.assertFalse(stats(self.root)["episodes"])

    def test_experiment_rejects_storage_failure(self):
        from astra.experience_eval import probe
        database(self.root, True).write_bytes(b"broken")
        with self.assertRaisesRegex(AstraError, "storage_measurement_failed"):
            probe(self.root, "E01", "hybrid", 12)

    def test_no_evidence_on_budget_stop(self):
        self.plan("E02", mode="learn")
        r = self.plan("E02", cap=4)
        self.assertTrue(r["memory"]["memory_applied"])
        self.assertFalse(r["memory"]["evidence_reverified"])
        self.assertEqual(r["chain"], [])

    def test_cli_requires_opt_in(self):
        args = Namespace(operation="run", task="P11", memory="off", memory_policy="hybrid")
        with self.assertRaisesRegex(AstraError, "invalid_memory_mode"):
            command(args)

    def test_unavailable_sqlite(self):
        args = Namespace(operation="run", task="P13", memory="read", memory_policy="hybrid")
        with patch.dict(sys.modules, {"astra.memory_planner": None}):
            # Simulate a build lacking the optional driver without changing the interpreter.
            import builtins
            original = builtins.__import__
            def missing(name, *a, **kw):
                if name == "memory_planner":
                    raise ModuleNotFoundError("missing", name="_sqlite3")
                return original(name, *a, **kw)
            with patch("builtins.__import__", side_effect=missing):
                r = command(args)
        self.assertTrue(r["verified"] and r["memory"]["size_applied"])
        self.assertEqual(r["memory"]["reason"], "sqlite_unavailable")
