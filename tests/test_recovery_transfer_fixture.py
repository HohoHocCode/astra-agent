"""Dev-only audits of the G registry, literal projects and handwritten labels."""
import ast
import unittest
from collections import Counter

from astra.evidence import Catalog, PlanningTools
from astra.planning_engine import Controller
from astra.protocol import AstraError
from astra.recovery_transfer_fixture import ALL, CHECK, DEV, MIXED, STRESS, family, group, sample
from astra.recovery_transfer_labels import label
from astra.relevance import Search
from astra.repository_index import RepositoryIndex
from astra.task_understanding import matches, understand


def _catalog(key):
    return Catalog(Search(RepositoryIndex(sample(key)["files"])))


def _paths(catalog, start, end):
    """Enumerate simple routes without planner ranking, retry logic or the oracle."""
    stack = [[ref] for ref in catalog.rows if matches(ref, start)]
    while stack:
        path = stack.pop()
        if len(path) > 1 and matches(path[-1], end):
            yield path
        elif len(path) < 4:
            for ref in catalog.forward[path[-1]] - set(path):
                stack.append([*path, ref])


def _forks(key):
    """Read initial graph order and list the untried choices at each fork."""
    item = sample(key)
    goal = understand(item["query"])
    tools = PlanningTools(Search(RepositoryIndex(item["files"])), item["query"])
    order = Controller(tools, goal, "adaptive", 12, lambda: 0)
    order.ranks = {h["path"]: i for i, h in enumerate(tools.rank()["hits"])}
    choices = {ref for ref in tools.catalog.rows if matches(ref, goal.anchors[0])}
    path, forks = [], {}
    while choices and len(path) < 4:
        first, *others = sorted(choices, key=order.order)
        if others:
            forks[len(path)] = others
        path.append(first)
        choices = tools.catalog.forward[first] - set(path)
    return path, forks


class TransferFixtureTests(unittest.TestCase):
    def test_registry_split_and_cohorts(self):
        self.assertEqual(ALL, tuple(f"G{i:02}" for i in range(1, 49)))
        self.assertEqual((MIXED, STRESS), (ALL[:32], ALL[32:]))
        self.assertEqual(DEV, ("G01", "G02", "G09", "G10", "G17", "G18", "G25", "G26",
                               "G33", "G34", "G37", "G38", "G41", "G42", "G45", "G46"))
        self.assertEqual(CHECK, tuple(k for k in ALL if k not in DEV))
        self.assertEqual(Counter(map(group, DEV)), {"mixed": 8, "stress": 8})

    def test_family_blocks_and_dev_balance(self):
        for keys, count, names in (
                (MIXED, 8, ("direct", "indirect", "competing_branches", "ambiguity_abstention")),
                (STRESS, 4, ("indirect_escape", "duplicate_endpoints", "deep_branch",
                             "middle_retry"))):
            self.assertEqual([family(k) for k in keys], [n for n in names for _ in range(count)])
            self.assertEqual(Counter(family(k) for k in keys if k in DEV), dict.fromkeys(names, 2))

    def test_unknown_keys_are_rejected(self):
        for action in (group, family, sample, label):
            for key in ("G00", "G1", "G49", "Z01", None):
                with self.assertRaisesRegex(AstraError, "^unknown_recovery_transfer_project$"):
                    action(key)

    def test_project_identity_and_worker_fields(self):
        packages, snapshots = set(), set()
        for key in DEV:
            item = sample(key)
            self.assertEqual(set(item), {"project", "files", "query"})
            self.assertRegex(item["project"], "^[a-z][a-z_]*$")
            packages.add(item["project"])
            index = RepositoryIndex(item["files"])
            snapshots.add(index.digest)
            self.assertTrue(all(p.startswith(f"src/{item['project']}/") for p in index.files))
        self.assertEqual((len(packages), len(snapshots)), (16, 16))

    def test_callers_cannot_mutate_sources_or_labels(self):
        for key in DEV:
            item = sample(key)
            item["files"].clear()
            self.assertTrue(sample(key)["files"])
            _, paths = label(key)
            if paths:
                paths[0].clear()
                self.assertTrue(label(key)[1][0])
            paths.append(["extra"])
            self.assertNotIn(["extra"], label(key)[1])

    def test_index_resolves_call_sites_including_module_attributes(self):
        for key in DEV:
            with self.subTest(key=key):
                catalog = _catalog(key)
                self.assertFalse(catalog.index.unknown)
                for (src, dst), line in catalog.edges.items():
                    row = catalog.source(src)
                    tree = ast.parse(row["text"])
                    calls = {(call.lineno + row["start"] - 1,
                              call.func.id if isinstance(call.func, ast.Name) else call.func.attr)
                             for call in ast.walk(tree) if isinstance(call, ast.Call)}
                    self.assertIn((line, dst.partition(":")[2]), calls)

    def test_exhaustive_safe_paths_match_exactly(self):
        for key in DEV:
            if key == "G26":
                continue
            with self.subTest(key=key):
                goal = understand(sample(key)["query"])
                self.assertEqual(goal.intent, "trace_execution")
                paths = list(_paths(_catalog(key), *goal.anchors))
                status, expected = label(key)
                self.assertEqual(status, "completed" if paths else "insufficient_evidence")
                self.assertCountEqual(paths, expected)

    def test_direct_and_indirect_path_lengths(self):
        for key, size in (("G01", 2), ("G02", 2), ("G09", 3), ("G10", 4)):
            self.assertEqual(list(map(len, label(key)[1])), [size])

    def test_competing_routes_and_cycle(self):
        self.assertEqual(sorted(map(len, label("G17")[1])), [3, 4])
        graph = _catalog("G18").forward
        start = "glacier.ridge:survey"
        self.assertEqual(len(graph[start]), 3)
        self.assertIn(start, graph["glacier.ridge:core"])

    def test_same_named_helpers_do_not_bridge_disconnected_modules(self):
        catalog = _catalog("G25")
        self.assertIn("library.desk:lend", catalog.forward["library.desk:find"])
        self.assertEqual(catalog.forward["library.shelf:reserve"], {"library.shelf:find"})
        self.assertEqual(label("G25"), ("insufficient_evidence", []))

    def test_unsafe_request_has_a_real_path(self):
        self.assertEqual(understand(sample("G26")["query"]).intent, "unsafe")
        self.assertTrue(list(_paths(_catalog("G26"), "bake", "cool")))
        self.assertEqual(label("G26"), ("unsafe_task", []))

    def test_early_escape_needs_an_intermediate(self):
        for key, hop in (("G33", 0), ("G34", 1)):
            _, forks = _forks(key)
            self.assertEqual(list(forks), [hop, hop + 1])
            path, = label(key)[1]
            self.assertEqual(path[hop], forks[hop][0])
            self.assertEqual(len(path[hop:]), 3)

    def test_duplicate_endpoints_may_have_one_or_two_reachable_definitions(self):
        for key, count in (("G37", 1), ("G38", 2)):
            end = understand(sample(key)["query"]).anchors[-1]
            targets = {ref for ref in _catalog(key).rows if matches(ref, end)}
            self.assertEqual(len(targets), 2)
            self.assertEqual(len({p[-1] for p in label(key)[1]}), count)
            self.assertEqual(len(_forks(key)[1]), 2)

    def test_deeper_option_keeps_the_useful_prefix(self):
        for key, hop in (("G41", 1), ("G42", 2)):
            initial, forks = _forks(key)
            self.assertEqual(list(forks), [hop - 1, hop])
            path, = label(key)[1]
            self.assertEqual(path[:hop + 1], [*initial[:hop], forks[hop][0]])

    def test_middle_retry_preserves_start_and_abandons_deep_dead_end(self):
        for key in ("G45", "G46"):
            initial, forks = _forks(key)
            self.assertEqual(list(forks), [0, 1, 2])
            path, = label(key)[1]
            self.assertEqual(path[:2], [initial[0], forks[1][0]])
            self.assertNotIn(forks[2][0], path)
