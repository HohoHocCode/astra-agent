"""Budget and ranking properties on in-memory code only."""
from collections import defaultdict
import unittest
from unittest.mock import patch

from astra.context_builder import byte_count
from astra.context_candidates import collect
from astra.context_intent import interpret
from astra.context_packing import _next, _priority, offers, pack, windows
from astra.context_scoring import POLICIES, Policy, relation_cues, score
from astra.dependency_graph import Graph
from astra.protocol import AstraError
from astra.relevance import Hit
from astra.repository_index import RepositoryIndex


A, B = "src/catalog.py", "src/order.py"
SAMPLE = {
    A: "def reserve_stock(n):\n    if not n:\n        raise ValueError('empty')\n    return n",
    B: "from catalog import reserve_stock as hold\n\ndef buy(n):\n    return hold(n)",
}


def candidates(files=None, query="Who calls reserve_stock?"):
    data = files or SAMPLE
    index = RepositoryIndex(data)
    hits = [Hit(p, 1, ("manual",)) for p in data]
    intent = interpret(query)
    units, _ = collect(index, hits, intent)
    return index, hits, units, intent


def selection(files=None, query="Who calls reserve_stock?", policy="C4", limit=8192, trace=None):
    index, hits, units, intent = candidates(files, query)
    settings = POLICIES[policy]
    scored = score(units, Graph(index), hits, intent, settings)
    ctx = pack(index, hits, scored, settings, limit, trace=trace)
    return ctx


def quoted(ctx):
    return "\n".join(s["text"] for r in ctx["evidence"] for s in r["snippets"])


class ContextScoreTests(unittest.TestCase):
    def test_skipped_statements_still_contribute_to_weights(self):
        files = {**SAMPLE, A: SAMPLE[A] + "\n" + "total = 0\n" * 180}
        index, hits, units, intent = candidates(files)
        graph = Graph(index)
        skipped = {}
        subset, _ = collect(index, hits, intent, sparse=True, graph=graph, skipped=skipped)
        n = sum(skipped.values())
        self.assertGreaterEqual(n, 180)
        self.assertEqual(len(subset) + n, len(units))
        for policy in POLICIES.values():
            self.assertEqual(score(units, graph, hits, intent, policy),
                             score(subset, graph, hits, intent, policy, skipped=n))

    def test_alias_relationship(self):
        index, hits, units, intent = candidates()
        marked, targets = relation_cues(Graph(index), hits, units, intent)
        self.assertIn((B, 4), marked)
        self.assertIn((A, "reserve_stock"), targets)

    def test_relationship_cannot_add_path(self):
        index, hits, units, intent = candidates()
        _, targets = relation_cues(Graph(index), hits[1:], units, intent)
        self.assertFalse(targets)

    def test_call_signal_improves_focus(self):
        index, hits, units, intent = candidates()
        scored = score(units, Graph(index), hits, intent, POLICIES["C4"])
        self.assertTrue(any(s.unit.path == B and "local_edge" in s.reasons for s in scored))

    def test_shadowed_alias_no_static_edge(self):
        files = {**SAMPLE, B: "from catalog import reserve_stock as hold\ndef buy(hold): return hold()"}
        index, hits, units, intent = candidates(files)
        self.assertEqual(relation_cues(Graph(index), hits, units, intent), (set(), set()))

    def test_specific_name_scores_above_a_partial_match(self):
        index, hits, units, intent = candidates(
            {A: "def stock(): return 1\ndef reserve_stock(): return 2"},
            "Locate the definition of reserve_stock")
        ordered = score(units, Graph(index), hits, intent, POLICIES["C2"])
        self.assertEqual(ordered[0].unit.start, 2)
        self.assertIn("identifier", ordered[0].reasons)

    def test_boundaries_not_substrings(self):
        ctx = selection({A: "def unreserve_stockpile(): return 2"}, "Locate reserve_stock")
        self.assertEqual(ctx["evidence"], [])

    def test_literal_score(self):
        index, hits, units, intent = candidates(query='Why "empty"?')
        best = score(units, Graph(index), hits, intent, POLICIES["C2"])[0]
        self.assertIn("literal", best.reasons)
        self.assertEqual(best.unit.role, "error")

    def test_unknown_policy(self):
        index, hits, units, intent = candidates()
        with self.assertRaisesRegex(AstraError, "unknown_builder"):
            score(units, Graph(index), hits, intent, Policy("unknown"))

    def test_no_duplicate_ablation(self):
        self.assertEqual(len(set(POLICIES.values())), len(POLICIES))


class ContextPackingTests(unittest.TestCase):
    def test_isolated_focus_bound_matches_unconditional_serialization(self):
        files = {A: "def reserve_stock():\n" + "    hold()\n" * 33,
                 B: "\n\n\n".join(f"def hold_{n}():\n    return 'đã giữ'" for n in range(7))}
        for limit in (2, 90, 175, 260, 390, 660, 768, 1024, 1500):
            with self.subTest(limit=limit):
                current = selection(files, "hold reserve_stock", limit=limit)
                with patch("astra.context_packing._cannot_add", return_value=False):
                    self.assertEqual(current, selection(files, "hold reserve_stock", limit=limit))

    def test_lazy_priority_matches_stable_rescan(self):
        body = "def buy():\n" + "    reserve_stock(1)\n" * 8
        index, hits, units, intent = candidates({A: body, B: body})
        for policy in POLICIES.values():
            rows = score(units, Graph(index), hits, intent, policy)
            pool = offers(index, hits, rows)
            remaining = list(pool)
            counts, served, covered = defaultdict(int), defaultdict(int), set()
            for n, chosen in enumerate(_next(pool, policy, covered, counts, served)):
                expected = max(remaining, key=lambda x: _priority(x, policy, covered,
                                                                  counts, served))
                self.assertIs(chosen, expected)
                remaining.remove(expected)
                if n % 3 != 1:  # Only accepted excerpts affect subsequent priorities.
                    unit = chosen.match.unit
                    counts[unit.path] += 1
                    served[unit.path, unit.owner] += 1
                    covered.update(chosen.match.coverage)
            self.assertFalse(remaining)

    def test_call_and_definition_survive(self):
        data = selection()
        self.assertIn("def reserve_stock", quoted(data))
        self.assertIn("return hold", quoted(data))

    def test_exact_budget_inclusive(self):
        src = {A: "STOCK = 'giá đã đổi'"}
        full = selection(src, "STOCK")
        self.assertEqual(full["bytes"], byte_count(full["evidence"]))
        self.assertEqual(selection(src, "STOCK", limit=full["bytes"]), full)
        under = selection(src, "STOCK", limit=full["bytes"] - 1)
        self.assertFalse(under["evidence"])
        self.assertEqual(under["rejected_for_size"], 1)

    def test_quote_escaping_inside_real_budget(self):
        ctx = selection({A: r'''SKU = 'café "tab"\t' '''}, "SKU")
        self.assertGreater(ctx["bytes"], len(quoted(ctx).encode()))
        self.assertEqual(ctx["bytes"], byte_count(ctx["evidence"]))

    def test_all_policies_charge_canonical_json(self):
        for policy in POLICIES:
            with self.subTest(policy=policy):
                data = selection(policy=policy, limit=512)
                self.assertLessEqual(data["bytes"], 512)
                self.assertEqual(data["bytes"], byte_count(data["evidence"]))
                self.assertTrue(data["evidence"])

    def test_no_partial_source_line(self):
        data = selection({A: "RELEASE = '" + "x" * 9000 + "'"}, "RELEASE")
        self.assertEqual(data["status"], "no_match")
        self.assertEqual(data["bytes"], 2)

    def test_header_and_short_scope_candidates(self):
        _, _, rows, _ = candidates()
        options = windows(next(u for u in rows if u.role == "error"))
        self.assertIn((1, 4), options[0])
        self.assertEqual(options[-1], ((3, 3),))

    def test_conserve_long_scope_boundaries(self):
        body = ("def distribute():\n" + "    local = 'other values'\n" * 380 +
                "    if missing:\n        raise LookupError('stock mismatch')\n    return local")
        data = selection({A: body}, 'Why "stock mismatch"?')
        self.assertIn("def distribute", quoted(data))
        self.assertIn("if missing", quoted(data))
        self.assertIn("raise LookupError", quoted(data))
        self.assertLess(data["bytes"], 1900)

    def test_nearby_ranges_are_disjoint_within_a_file(self):
        data = selection(query="How does reserve_stock handle empty stock?")
        for row in data["evidence"]:
            end = 0
            for span in row["snippets"]:
                self.assertGreater(span["start"], end)
                end = span["end"]
                self.assertLessEqual(span["end"], len(SAMPLE[row["path"]].split("\n")))

    def test_no_repeated_path_on_overlapping_evidence(self):
        data = selection(query="reserve_stock empty ValueError")
        self.assertEqual(len(data["evidence"]), len({s["path"] for s in data["evidence"]}))

    def test_traces_never_supply_a_score(self):
        trace = {"budget": set()}
        self.assertEqual(selection(trace=trace), selection())
        self.assertTrue(trace["choices"])

    def test_minimum_empty_array(self):
        self.assertEqual(selection(limit=2)["bytes"], 2)
        for bad in (1, 8193):
            with self.assertRaisesRegex(AstraError, "evidence_budget"):
                selection(limit=bad)

    def test_source_order_and_exact_text(self):
        data = selection()
        for row in data["evidence"]:
            for span in row["snippets"]:
                lines = SAMPLE[row["path"]].split("\n")
                self.assertEqual(span["text"], "\n".join(lines[span["start"]-1:span["end"]]))
