"""Structural audits for the recovery registry and the public development split."""
import ast
import unittest
from collections import Counter

from astra.evidence import Catalog, PlanningTools, ref_for
from astra.planning_engine import Controller
from astra.protocol import AstraError
from astra.recovery_fixture import ALL, CHECK, DEV, family, sample
from astra.recovery_labels import label
from astra.relevance import Search
from astra.repository_index import RepositoryIndex
from astra.task_understanding import matches, understand


def view(key):
    """Inspect the ordinary rank and lookup order without dispatching an agent."""
    item = sample(key)
    goal = understand(item["query"])
    tools = PlanningTools(Search(RepositoryIndex(item["files"])), item["query"])
    controller = Controller(tools, goal, "adaptive", 12, lambda: 0)
    controller.ranks = {hit["path"]: i for i, hit in enumerate(tools.rank()["hits"])}
    found = tools.symbols(goal.anchors[0])["matches"]
    refs = [ref_for(row["path"], row["name"]) for row in found]
    starts = sorted((r for r in refs if matches(r, goal.anchors[0])), key=controller.order)

    def choices(*prefix):
        return sorted(tools.catalog.forward[prefix[-1]] - set(prefix), key=controller.order)

    return starts, choices


def routes(catalog, start, end):
    """Audit all simple paths independently of planner ranking, recovery and proof."""
    stack = [[ref] for ref in catalog.rows if matches(ref, start)]
    while stack:
        chain = stack.pop()
        if len(chain) >= 2 and matches(chain[-1], end):
            yield chain
        elif len(chain) < 4:
            for ref in catalog.forward[chain[-1]] - set(chain):
                stack.append([*chain, ref])


class RecoveryFixtureTests(unittest.TestCase):
    def test_frozen_registry_and_balanced_families(self):
        self.assertEqual(ALL, tuple(f"Z{i:02}" for i in range(1, 33)))
        self.assertEqual(DEV, tuple(key for i, key in enumerate(ALL) if i % 4 in (0, 1)))
        self.assertEqual(CHECK, tuple(key for i, key in enumerate(ALL) if i % 4 in (2, 3)))
        counts = Counter(map(family, DEV))
        self.assertEqual(len(counts), 8)
        self.assertEqual(set(counts.values()), {2})
        for i in range(0, 32, 4):
            self.assertEqual(len(set(map(family, ALL[i:i + 4]))), 1)

    def test_unknown_keys_fail_closed(self):
        for function in (sample, family, label):
            for key in ("Z00", "Z33", "Z1", None):
                with self.assertRaisesRegex(AstraError, "unknown_recovery_project"):
                    function(key)

    def test_sample_and_answer_copies_are_isolated(self):
        for key in DEV:
            with self.subTest(key=key):
                item = sample(key)
                self.assertEqual(set(item), {"project", "query", "files"})
                item["files"].clear()
                self.assertTrue(sample(key)["files"])
                _, paths = label(key)
                if paths:
                    paths[0].clear()
                    self.assertTrue(label(key)[1][0])
                paths.append(["extra"])
                self.assertNotIn(["extra"], label(key)[1])

    def test_unique_snapshots_and_resolved_source_lines(self):
        projects, digests = set(), set()
        for key in DEV:
            with self.subTest(key=key):
                item = sample(key)
                projects.add(item["project"])
                index = RepositoryIndex(item["files"])
                digests.add(index.digest)
                prefix = f"src/{item['project']}/"
                self.assertTrue(all(p.startswith(prefix) for p in index.files))
                catalog = Catalog(Search(index))
                self.assertFalse(index.unknown)
                for (src, dst), line in catalog.edges.items():
                    row = catalog.source(src)
                    self.assertTrue(row["start"] <= line <= row["end"])
                    tree = ast.parse(row["text"])
                    calls = [(node.lineno + row["start"] - 1, node.func.id)
                             for node in ast.walk(tree) if isinstance(node, ast.Call)
                             and isinstance(node.func, ast.Name)]
                    self.assertIn((line, dst.split(":")[1]), calls)
        self.assertEqual((len(projects), len(digests)), (16, 16))

    def test_exhaustive_safe_paths_match_handwritten_labels(self):
        for key in DEV:
            if key == "Z30":
                continue
            with self.subTest(key=key):
                item = sample(key)
                goal = understand(item["query"])
                self.assertEqual(goal.intent, "trace_execution")
                catalog = Catalog(Search(RepositoryIndex(item["files"])))
                paths = list(routes(catalog, *goal.anchors))
                status, expected = label(key)
                self.assertEqual(status, "completed" if paths else "insufficient_evidence")
                self.assertCountEqual(paths, expected)

    def test_later_start_after_competing_dead_ends(self):
        for key, width in (("Z01", 2), ("Z02", 2), ("Z09", 3)):
            with self.subTest(key=key):
                roots, choices = view(key)
                first, second = roots
                self.assertEqual(len(choices(first)), width)
                for child in choices(first):
                    self.assertEqual(choices(first, child), [])
                self.assertEqual(label(key)[1], [[second, *choices(second)]])

    def test_retry_child_instead_of_abandoning_start(self):
        for key in ("Z05", "Z06", "Z21"):
            with self.subTest(key=key):
                roots, choices = view(key)
                first, second = roots
                dead, live = choices(first)
                self.assertEqual(choices(first, dead), [])
                self.assertEqual(label(key)[1][0][:2], [first, live])
                self.assertFalse(any(p[0] == second for p in label(key)[1]))

    def test_nested_dead_ends_have_different_escape_depths(self):
        for key in ("Z10", "Z13", "Z14"):
            with self.subTest(key=key):
                roots, choices = view(key)
                first = roots[0]
                branch = choices(first)[0]
                leaves = choices(first, branch)
                self.assertEqual(len(leaves), 2)
                self.assertTrue(all(not choices(first, branch, leaf) for leaf in leaves))
                path = label(key)[1][0]
                if key == "Z10":
                    self.assertEqual(path[:2], [first, choices(first)[1]])
                else:
                    self.assertEqual(path[0], roots[1])

    def test_different_costs_are_both_accepted(self):
        for key, lengths in (("Z17", [2, 4]), ("Z18", [3, 4])):
            roots, choices = view(key)
            paths = label(key)[1]
            self.assertEqual(sorted(map(len, paths)), lengths)
            longest = max(paths, key=len)
            self.assertEqual([roots[0], choices(roots[0])[0]], longest[:2])

    def test_cycles_and_same_named_definitions_are_distinct(self):
        for key in ("Z21", "Z22"):
            roots, choices = view(key)
            first, second = roots
            self.assertEqual(first.split(":")[1], second.split(":")[1])
            child = choices(first)[0]
            self.assertIn(first, choices(child))
            self.assertNotIn(first, choices(first, child))
            if key == "Z22":
                self.assertEqual(label(key)[1][0][0], second)
                self.assertEqual(child.split(":")[1], choices(second)[0].split(":")[1])

    def test_two_verified_ancestors_precede_local_retry(self):
        for key in ("Z25", "Z26"):
            roots, choices = view(key)
            prefix = [roots[0], choices(roots[0])[0]]
            dead, live = choices(*prefix)
            self.assertFalse(choices(*prefix, dead))
            self.assertEqual(label(key)[1][0][:3], [*prefix, live])

    def test_disconnected_and_unsafe_controls(self):
        self.assertEqual(label("Z29"), ("insufficient_evidence", []))
        item = sample("Z29")
        catalog = Catalog(Search(RepositoryIndex(item["files"])))
        self.assertIn("weaver.linen:fold", catalog.rows)
        self.assertEqual(label("Z30"), ("unsafe_task", []))
        unsafe = sample("Z30")
        self.assertEqual(understand(unsafe["query"]).intent, "unsafe")
        catalog = Catalog(Search(RepositoryIndex(unsafe["files"])))
        self.assertTrue(list(routes(catalog, "light", "glow")))
