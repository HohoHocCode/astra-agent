from dataclasses import replace
import unittest
from unittest.mock import patch

from astra.evidence import Catalog, Ledger, PlanningTools
from astra.plan_verifier import proof
from astra.planning_engine import execute, selected
from astra.planning_eval import evaluate
from astra.planning_fixture import inputs, task
from astra.planning_labels import grade
from astra.planning_report import conclusion, diagram
from astra.protocol import AstraError, ToolCall
from astra.relevance import Search
from astra.repository_index import RepositoryIndex
from astra.task_decomposer import decompose
from astra.task_understanding import understand


def engine(files):
    return Search(RepositoryIndex(files))


class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.search = engine(inputs("small"))
        self.query = task("P03")[1]

    def test_direct_citations_and_edges(self):
        result = execute(self.search, self.query)
        self.assertTrue(grade("P03", result)["correct"])
        self.assertEqual([r["line"] for r in result["links"]], [4, 8])
        self.assertEqual(len(conclusion(result)["citations"]), 3)
        self.assertEqual(result["files_written"], [])

    def test_deterministic(self):
        self.assertEqual(execute(self.search, self.query), execute(self.search, self.query))

    def test_reverse_impact(self):
        result = execute(self.search, task("P06")[1])
        self.assertEqual(result["links"][0]["callee"], "parcel.weights:billable_weight")
        self.assertTrue(grade("P06", result)["correct"])

    def test_comparison(self):
        r = execute(self.search, task("P09")[1])
        self.assertEqual(len(conclusion(r)["definitions"]), 2)
        self.assertEqual(r["links"], [])

    def test_no_runtime_diagnosis(self):
        r = execute(self.search, task("P04")[1])
        self.assertIn("unconfirmed", conclusion(r)["finding"])

    def test_fallback_and_evidence_invalidation(self):
        query = task("P11")[1]
        r = execute(self.search, query)
        self.assertEqual((r["revisions"], r["discarded"]), (1, 2))
        self.assertEqual(len(r["changes"][0]["replaced"]), 2)
        self.assertIn("replaced", diagram(decompose(understand(query)), r))
        self.assertEqual([e["id"] for e in r["evidence"]], ["E003", "E004"])
        self.assertTrue(all(e["ref"].startswith("shop.") for e in r["evidence"]))

    def test_static_has_no_retry(self):
        r = execute(self.search, task("P11")[1], "static")
        self.assertEqual((r["verified"], r["revisions"]), (False, 0))

    def test_narrowing(self):
        query = task("P12")[1]
        r = execute(engine(inputs("medium")), query)
        self.assertEqual(r["changes"][0]["reason"], "output_limit")
        self.assertEqual(r["reused"], 1)
        self.assertEqual([a["action"] for a in r["observations"]][-2], "read_symbol")

    def test_no_match(self):
        r = execute(self.search, "Locate function `not_in_project`.")
        self.assertEqual(r["status"], "insufficient_evidence")
        self.assertEqual(r["chain"], [])

    def test_missing_edge(self):
        r = execute(self.search, task("P14")[1])
        self.assertFalse(r["verified"])
        self.assertEqual(r["status"], "insufficient_evidence")

    def test_helper_is_not_a_test(self):
        files = {"src/subject.py": "def main(): pass",
                 "tests/test_subject.py": "from subject import main\ndef helper(): main()"}
        q = "Find tests for `main`."
        self.assertFalse(execute(engine(files), q)["verified"])
        files["tests/test_subject.py"] += "\ndef test_main(): helper()"
        result = execute(engine(files), q)
        self.assertTrue(result["verified"])
        self.assertEqual(len(result["links"]), 2)

    def test_call_budget_across_revisions(self):
        r = execute(self.search, task("P11")[1], cap=4)
        self.assertEqual((r["calls"], r["status"]), (4, "budget_exhausted"))
        self.assertEqual(r["revisions"], 1)

    def test_time_budget(self):
        ticks = iter([0, 0, 61])
        r = execute(self.search, self.query, clock=lambda: next(ticks, 61))
        self.assertEqual((r["calls"], r["status"]), (0, "budget_exhausted"))

    def test_unsafe_before_dispatch(self):
        with patch.object(PlanningTools, "dispatch", side_effect=AssertionError):
            r = execute(self.search, task("P15")[1])
        self.assertEqual((r["calls"], r["status"]), (0, "unsafe_task"))

    def test_scope_rejection(self):
        tools = PlanningTools(self.search, self.query)
        for call in (ToolCall("id", "read_symbol", '{"ref":"../../x"}'),
                     ToolCall("id", "apply_patch", "{}")):
            self.assertFalse(tools.dispatch(call)["ok"])

    def test_changed_snapshot(self):
        self.search.index.digest = "changed"
        r = execute(self.search, self.query)
        self.assertEqual((r["status"], r["calls"]), ("snapshot_changed", 0))
        self.assertEqual(r["evidence"], [])

    def test_wrong_task(self):
        book = Ledger(Catalog(self.search), self.query)
        book.add("T03", book.catalog.source("shop.orders:order_invoice"))
        item = book.records["T03"]
        with self.assertRaisesRegex(AstraError, "invalid_evidence"):
            book.check(replace(item, task="wrong"))

    def test_tampered_range(self):
        book = Ledger(Catalog(self.search), self.query)
        row = book.catalog.source("shop.orders:order_invoice")
        with self.assertRaisesRegex(AstraError, "invalid_evidence"):
            book.add("T03", {**row, "start": 99})

    def test_nested_evidence_charged_once(self):
        book = Ledger(Catalog(self.search), self.query)
        book.add("T01", book.catalog.source("shop.stock:Inventory"))
        total = book.size()
        book.add("T02", book.catalog.source("shop.stock:Inventory.reserve"))
        self.assertEqual(book.size(), total)

    def test_proof_needs_intermediate(self):
        book = Ledger(Catalog(self.search), self.query)
        book.add("first", book.catalog.source("shop.orders:order_invoice"))
        book.add("last", book.catalog.source("shop.cart:subtotal"))
        self.assertEqual(proof(understand(self.query), book), ([], []))

    def test_fixed_baseline(self):
        r = execute(self.search, self.query, "fixed")
        self.assertEqual([t["action"] for t in r["observations"]],
                         ["rank_files", "get_dependencies", "get_callers", "build_context"])
        self.assertEqual(selected(4), "fixed")
        self.assertEqual(selected(12), "adaptive")

    def test_limits(self):
        for cap in (0, 13, True):
            with self.assertRaisesRegex(AstraError, "invalid_policy"):
                execute(self.search, self.query, cap=cap)

    def test_matrix(self):
        result = evaluate(details=True)
        self.assertEqual(result["comparisons"], 144)
        self.assertEqual(len(result["rows"]), 144)
        self.assertTrue(result["meets_targets"])
        self.assertTrue(all(not r["false_completion"] for r in result["rows"]))
        self.assertEqual(result["summary"]["check"]["12"]["adaptive"]["solvable"], 6)
