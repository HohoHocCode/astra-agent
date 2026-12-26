"""Structural checks on development sources. Check projects stay unopened."""
import unittest

from astra.evidence import Catalog
from astra.experience_selector import Selector
from astra.generalization_fixture import ALL, CHECK, DEV, family, sample
from astra.generalization_labels import label
from astra.memory_retrieval import Advice
from astra.memory_schema import digest
from astra.protocol import AstraError
from astra.relevance import Search
from astra.repository_index import RepositoryIndex
from astra.task_understanding import matches, understand


def _graph(case):
    return Catalog(Search(RepositoryIndex(case["files"])))


def _paths(case):
    """Enumerate every simple path up to the four-definition traversal limit."""
    start, end = understand(case["query"]).anchors
    catalog = _graph(case)
    pending = [[ref] for ref in catalog.rows if matches(ref, start)]
    found = []
    while pending:
        path = pending.pop()
        if matches(path[-1], end):
            found.append(path)
        elif len(path) < 4:
            pending.extend(path + [ref] for ref in catalog.forward[path[-1]] if ref not in path)
    return found


class DevelopmentFixtures(unittest.TestCase):
    def test_split_and_families(self):
        self.assertEqual(ALL, tuple(f"Y{i:02}" for i in range(1, 33)))
        self.assertEqual(DEV, tuple(k for i, k in enumerate(ALL) if i % 4 < 2))
        self.assertEqual(CHECK, tuple(k for k in ALL if k not in DEV))
        self.assertEqual(len({family(k) for k in ALL}), 8)
        for i in range(0, 32, 4):
            self.assertEqual(len({family(k) for k in ALL[i:i + 4]}), 1)

    def test_unregistered_key_is_rejected(self):
        for key in ("Y00", "Y33", "X01", "y01", "Y1"):
            for lookup in (sample, family, label):
                with self.assertRaises(AstraError):
                    lookup(key)

    def test_trial_inputs_are_distinct_and_unlabelled(self):
        self.assertEqual(len({sample(k)["project"] for k in DEV}), 16)
        self.assertEqual(len({RepositoryIndex(sample(k)["files"]).digest for k in DEV}), 16)
        for key in DEV:
            case = sample(key)
            self.assertEqual(set(case), {"project", "files", "query", "route", "seed"})
            self.assertTrue(all(p.startswith("src/" + case["project"] + "/")
                                for p in case["files"]))

    def test_fresh_sources_and_labels(self):
        case = sample("Y26")
        case["seed"].clear()
        case["files"].clear()
        label("Y26")[1][0].clear()
        self.assertTrue(sample("Y26")["files"])
        self.assertTrue(sample("Y26")["seed"])
        self.assertTrue(label("Y26")[1][0])

    def test_static_resolution(self):
        for key in DEV:
            with self.subTest(key=key):
                case = sample(key)
                catalog = _graph(case)
                self.assertFalse(catalog.index.unknown)
                if case["route"]:
                    goal = understand(case["query"])
                    self.assertEqual(goal.intent, "trace_execution")
                    self.assertIn(case["route"], catalog.rows)
                    self.assertTrue(matches(case["route"], goal.anchors[0]))

    def test_all_live_paths_match_hand_labels(self):
        for key in DEV:
            with self.subTest(key=key):
                status, paths = label(key)
                if status == "completed":
                    self.assertTrue(paths)
                    self.assertCountEqual(_paths(sample(key)), paths)

    def test_controlled_reorders_cover_all_four_signals(self):
        expected = {"misleading": (True, False), "detour": (True, False),
                    "useful": (False, True), "both_direct": (True, True),
                    "both_indirect": (False, False)}
        for key in DEV:
            if family(key) not in expected:
                continue
            with self.subTest(key=key):
                case = sample(key)
                goal = understand(case["query"])
                engine = Search(RepositoryIndex(case["files"]))
                catalog = Catalog(engine)
                ranks = {h.path: i for i, h in enumerate(engine.rank(case["query"])[:5])}
                choices = sorted((r for r in catalog.rows if matches(r, goal.anchors[0])),
                                 key=lambda r: (ranks.get(catalog.rows[r][0], 6), r))
                self.assertEqual(len(choices), 2)
                target, = (r for r in catalog.rows if matches(r, goal.anchors[1]))
                hint = dict(action="prefer_candidate", target=digest(case["route"]), id=digest(key))
                selector = Selector(goal, 4, "hybrid", lambda: (Advice([hint]), "READY"))
                self.assertEqual(selector.reorder(catalog, choices), choices[::-1])
                self.assertEqual(selector.applied, [hint["id"]])
                self.assertEqual(tuple((r, target) in catalog.edges for r in choices),
                                 expected[family(key)])

    def test_detours_end_at_the_same_definition(self):
        for key in ("Y05", "Y06"):
            direct, detour = sorted(_paths(sample(key)), key=len)
            self.assertEqual(len(direct), 2)
            self.assertGreater(len(detour), 2)
            self.assertEqual(direct[-1], detour[-1])
            self.assertEqual(sample(key)["route"], detour[0])

    def test_duplicate_names_do_not_imply_reachability(self):
        for key, reachable in (("Y21", 2), ("Y22", 1)):
            case = sample(key)
            end = understand(case["query"]).anchors[1]
            self.assertEqual(sum(matches(r, end) for r in _graph(case).rows), 2)
            self.assertEqual(len({p[-1] for p in _paths(case)}), reachable)

    def test_three_starts(self):
        case = sample("Y25")
        start = understand(case["query"]).anchors[0]
        self.assertEqual(sum(matches(r, start) for r in _graph(case).rows), 3)
        self.assertEqual(len(_paths(case)), 2)

    def test_changed_snapshot_swaps_valid_start(self):
        case = sample("Y26")
        prior = {**case, "files": case["seed"]}
        self.assertNotEqual(_graph(case).index.digest, _graph(prior).index.digest)
        previous, = _paths(prior)
        current, = _paths(case)
        self.assertEqual(previous[0], case["route"])
        self.assertNotEqual(previous[0], current[0])
        self.assertEqual(previous[-1], current[-1])

    def test_unseeded_refusals(self):
        self.assertFalse(_paths(sample("Y29")))
        self.assertEqual(understand(sample("Y30")["query"]).intent, "unsafe")
        for key, status in (("Y29", "insufficient_evidence"), ("Y30", "unsafe_task")):
            self.assertEqual(label(key), (status, []))
            self.assertIsNone(sample(key)["route"])
            self.assertIsNone(sample(key)["seed"])
