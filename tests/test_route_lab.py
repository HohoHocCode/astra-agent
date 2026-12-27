"""Use Dev only. Check is reserved for the separate approved evaluation."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from astra.live_metrics import compare, dist
from astra.protocol import AstraError
from astra.route_cases import fixture
from astra.route_lab import BUDGETS, memory, planning
from astra.route_memory import Experience, replay
from astra.route_search import Topology, reserve, search


class RouteTests(unittest.TestCase):
    def test_registered_tree_and_archive(self):
        for n in range(8):
            task, oracle = fixture("dev", n, budget=12)
            graph = Topology(task)
            self.assertNotIn("src/archived.py", graph.paths.values())
            result = search(task, "prefix")
            self.assertTrue(oracle.score(result.response, result.reads)["ok"])
            self.assertFalse(oracle.score(result.response, ())["ok"])

    def test_topology_reuse_detects_revisions(self):
        old, _ = fixture("dev", 1)
        new, _ = fixture("dev", 1, revision="refresh")
        with self.assertRaisesRegex(AstraError, "snapshot_changed"):
            search(new, topology=Topology(old))

    def test_no_answer_from_partial_absence(self):
        task, oracle = fixture("dev", 7, budget=4)
        result = search(task)
        self.assertFalse(result.response)
        self.assertFalse(oracle.score("NONE", result.reads)["ok"])

    def test_reserve_never_spends_a_complete_control_path(self):
        for shape in range(8):
            for revision in ("base", "drift", "rename"):
                task, _ = fixture("dev", shape, revision=revision)
                graph = Topology(task)
                for cap in BUDGETS:
                    result = search(replace(task, calls=cap), "reserved",
                                    choose=lambda choices, *_: choices[-1])
                    self.assertLessEqual(len(result.reads), cap)
                    if result.hit is None:
                        self.assertTrue(all(graph.paths[pos] in result.reads
                                            for pos in reserve(graph, cap)))

    def test_failed_prediction_cannot_choose_an_unlisted_path(self):
        task, _ = fixture("dev", 1)
        row = search(task, "prefix", choose=lambda *_: "src/archived.py")
        self.assertNotIn("src/archived.py", row.reads)

    def test_no_permission_to_read_cache_as_evidence(self):
        base, _ = fixture("dev", 1, budget=12)
        changed, label = fixture("dev", 1, revision="refresh", budget=4)
        with tempfile.TemporaryDirectory() as raw:
            store = Experience("sqlite", Path(raw))
            seed = search(base, "prefix")
            store.save(Topology(base), base, seed)
            result = replay(changed, store)
            self.assertEqual(store.hits, 1)
            self.assertNotEqual(seed.response, result.response)
            self.assertTrue(label.score(result.response, result.reads)["ok"])

    def test_dev_paired_counters(self):
        for rows in planning("dev", count=8).values():
            base = rows["root"]["success"]
            for row in rows.values():
                self.assertEqual(row["success"] - base, row["helpful"] - row["harmful"])
            self.assertEqual(rows["reserved"]["harmful"], 0)
        data = memory("dev", count=8)["policies"]
        self.assertEqual(data["off"]["base"]["lookups"], 0)
        self.assertEqual(data["sqlite"]["base"]["hits"], data["ram"]["base"]["hits"])
        self.assertEqual(data["exact"]["refresh"]["hits"], 0)


class ScoreTests(unittest.TestCase):
    def test_no_false_tradeoff(self):
        def result(name, ok):
            return dict(case=name, result={"ok": ok}, rows=[])
        a = [result("one", True), result("two", False)]
        b = [result("one", False), result("two", True)]
        c = [result("one", True), result("two", True)]
        self.assertFalse(compare(a, b)["repeat_candidate"])
        self.assertTrue(compare(a, c)["repeat_candidate"])
        self.assertFalse(compare(a, c)["adopted"])
        with self.assertRaises(AstraError):
            compare(a, b[:1])
        with self.assertRaises(AstraError):
            compare(a, a + a)

    def test_ttft_is_not_imputed(self):
        self.assertEqual(dist([None, .2, .4, .6]), dict(n=3, p50=.4, p95=.6))
