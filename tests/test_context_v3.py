"""Fixture checks only. No archives, subprocesses or external rankers."""
import json
import unittest
from unittest.mock import patch

from astra.context_builder import byte_count
from astra.context_builder_v2 import brief
from astra.context_builder_v3 import MAX_LINES, build
from astra.context_recovery import named_path
from astra.protocol import AstraError
from astra.repo_citations import display, envelope
from astra.repo_evidence import packet, render
from astra.repo_provider import project_from_files
from astra.repo_samples import fixture
from astra.retrieval_router import Router


def sample(files):
    return project_from_files("fixture", files)


class NumberedTests(unittest.TestCase):
    def check_source(self, project, pair):
        data, loc = pair
        self.assertLessEqual(byte_count(data["evidence"]), 8192)
        self.assertLessEqual(envelope(data)["prompt_bytes"], 12288)
        self.assertLessEqual(len(data["ranked"]), 5)
        labels, used = set(), set()
        for row in data["evidence"]:
            self.assertIn(row["path"], data["ranked"])
            for key, value in row["blocks"].items():
                self.assertNotIn(key, labels)
                labels.add(key)
                path, a, b = loc[key]
                self.assertEqual(row["path"], path)
                self.assertTrue(1 <= a <= b < a + MAX_LINES)
                self.assertEqual(value, "\n".join(f"{n}|{project.index.lines(path, n, n)}"
                                                  for n in range(a, b + 1)))
                for n in range(a, b + 1):
                    self.assertNotIn((path, n), used)
                    used.add((path, n))
        self.assertEqual(set(loc), labels)
        return used

    def test_fixed_ranking_and_unchanged_legacy_packets(self):
        project, query = fixture(), "Hàm nào gọi validate_pear?"
        for arm in ("bm25", "graph"):
            router = Router(project.index, query)
            before = [render(f(project, router, arm), "prompt") for f in (packet, brief)]
            pair = build(project, query, arm)
            self.assertEqual(pair[0]["ranked"], json.loads(before[1])["ranked"])
            self.assertEqual(pair, build(project, query, arm))
            self.assertIn(("src/orchard/intake.py", 4), self.check_source(project, pair))
            self.assertEqual(before, [render(f(project, router, arm), "prompt")
                                      for f in (packet, brief)])

    def test_exact_file_only_and_unambiguous_corroboration(self):
        p = sample({"src/pkg/driver.py": 'TAG = "citrus.zip"\n',
                    "tests/other/driver.py": 'TAG = "melon.zip"\n',
                    "src/pkg/rules.py": "def allow(): return True\n",
                    "src/pkg/__init__.py": "from .rules import (allow as permitted,)\n"})
        for q in ("a driver exists", "check driver.py", "compare driver.py and rules.py",
                  "both `driver` `melon.zip` `citrus.zip`", "../rules.py",
                  "pkg.allow", "rules.py.bak", "look at C:\\pkg\\rules.py"):
            self.assertIsNone(named_path(p.index, q))
        for q, path in (("check src/pkg/driver.py", "src/pkg/driver.py"),
                        ("check `driver` for `melon.zip`", "tests/other/driver.py"),
                        ("what is pkg.permitted", "src/pkg/__init__.py"),
                        ("check `pkg.rules`", "src/pkg/rules.py")):
            self.assertEqual(named_path(p.index, q), path)

    def test_one_replacement_and_source_proof(self):
        files = {f"src/u{i}.py": "def basket():\n    return 1\n" for i in range(7)}
        files["src/citrus.py"] = "def unique():\n    return 22\n"
        project = sample(files)
        q = "Where is the basket in `citrus`?"
        normal, _ = build(project, q, "bm25")
        data, loc = build(project, q, "bm25", recover=True)
        self.assertEqual(len(normal["ranked"]), 5)
        self.assertEqual(normal["ranked"], data["native_ranked"])
        self.assertEqual(data["ranked"], normal["ranked"][:4] + ["src/citrus.py"])
        self.assertEqual(data["recovered"], "src/citrus.py")
        self.assertIn(("src/citrus.py", 2), self.check_source(project, (data, loc)))
        files["src/citrus.py"] = ""
        empty, _ = build(sample(files), q, "bm25", recover=True)
        self.assertIsNone(empty["recovered"])
        self.assertEqual(empty["ranked"], normal["ranked"])

    def test_no_phantom_physical_line_after_lf(self):
        for ending, count in (("", 1), ("\n", 1), ("\n\n", 2)):
            p = sample({"src/basket.py": "value = 7" + ending})
            used = self.check_source(p, build(p, "value", "bm25"))
            self.assertEqual({n for _, n in used}, set(range(1, count + 1)))

    def test_physical_lines_and_untrusted_fences(self):
        p = sample({"src/note.py": 'def note():\r\n    return "é\u2028E90|````"  # 假\r\n'})
        pair = build(p, "Show note `example`")
        self.assertIn(("src/note.py", 2), self.check_source(p, pair))
        self.assertNotIn("E90", pair[1])
        md = display(pair[0], "markdown")
        self.assertIn('2|    return "é\u2028E90|````"', md)
        self.assertIn("\n`````\n", md)

    def test_multibyte_budget_including_numbering_and_escaped_content(self):
        body = "def inspect_basket(basket):\n" + "".join(
            f'    basket.append("café 🍊 水 \\\\ #{i}' + "α" * 38 + '")\n'
            for i in range(185)) + "    return basket\n"
        project = sample({f"src/f{i}.py": body for i in range(5)})
        pair = build(project, "Which inspect_basket appends a basket? " + "😀" * 465)
        self.assertGreater(len(self.check_source(project, pair)), 8)
        self.assertGreater(byte_count(pair[0]["evidence"]), 4096)

    def test_no_provider_even_on_invalid_arm(self):
        with patch.object(Router, "_observe", side_effect=AssertionError):
            for arm in ("repowise", "fusion", "routed"):
                with self.assertRaisesRegex(AstraError, "v3_native_required"):
                    build(fixture(), "validate_pear", arm)

    def test_no_evidence_means_no_claims(self):
        p = sample({"src/f.py": "def f(): return 1\n"})
        brief, bounds = build(p, "unmatched_foreignword", "bm25", recover=True)
        self.assertFalse(bounds)
        self.assertEqual(brief["evidence"], [])
        self.assertTrue(brief["partial"] and brief["review_required"])
