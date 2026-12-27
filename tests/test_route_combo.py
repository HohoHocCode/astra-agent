"""Test construction and behavior on development data only."""
from dataclasses import replace
import unittest

from astra.protocol import AstraError
from astra.route_cases import ENTRY, SHAPES
from astra.route_combo import CHANGES, POLICIES, TREES, compose, fresh, learn
from astra.route_search import Topology


class CompositePolicyTests(unittest.TestCase):
    def test_disjoint_templates_and_status(self):
        self.assertEqual(len(set(TREES)), 8)
        self.assertFalse(set(TREES) & {shape for _, shape in SHAPES})
        for idx in range(32):
            problem, oracle = fresh("dev", idx)
            self.assertIn(ENTRY, oracle.proof)
            self.assertNotIn("src/unused.py", oracle.proof)
            self.assertEqual(oracle.answer == "NONE", idx >= 24)
            self.assertFalse(oracle.score(oracle.answer, set())["ok"])
            self.assertTrue(oracle.score(oracle.answer, problem.files)["ok"])

    def test_fresh_verified_path_has_no_stored_solution(self):
        problem, _ = fresh("dev", 0)
        route, store = learn(problem, Topology(problem))
        self.assertEqual(len(store.records), 1)
        hint = next(iter(store.records.values()))
        self.assertEqual(hint.path, route.hit)
        self.assertEqual(hint.rejected, ())
        unrelated = replace(problem, zone=problem.zone + "other")
        self.assertIsNone(store.load(Topology(unrelated), unrelated))
        changed, _ = fresh("dev", 0, revision="refresh")
        with self.assertRaisesRegex(AstraError, "snapshot_changed"):
            compose(changed, Topology(problem), "first6", {6: store})

    def test_current_evidence_on_hits_and_misses(self):
        for idx in range(8):
            stores = {}
            for cap in (6, 12):
                task, _ = fresh("dev", idx, cap=cap)
                _, stores[cap] = learn(task, Topology(task))
            for revision in CHANGES:
                task, oracle = fresh("dev", idx, revision, cap=4)
                graph = Topology(task)
                control = compose(task, graph, "reserved", stores)[0]
                for name in POLICIES:
                    trial, hit, used = compose(task, graph, name, stores)
                    if revision != "same" or not used:
                        self.assertFalse(hit and revision != "same")
                        self.assertEqual(control, trial)
                    self.assertLessEqual(len(trial.reads), 4)
                    if trial.response:
                        self.assertTrue(oracle.score(trial.response, trial.reads)["ok"])
                    if used and name.startswith("first"):
                        self.assertTrue(hit)
                        self.assertTrue(oracle.score(trial.response, trial.reads)["ok"])
