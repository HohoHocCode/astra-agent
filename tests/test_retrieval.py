import unittest
from unittest.mock import Mock

from astra.agent import run
from astra.context_builder import BUDGETS, build
from astra.investigation import ReadTools, investigate, project
from astra.protocol import AstraError, Completion, Message, Request, ToolCall, Usage, encode
from astra.relevance import DEFAULT, METHODS, Search
from astra.repository_index import RepositoryIndex
from astra.retrieval_cases import pressure
from astra.retrieval_eval import evaluate, mandatory, score, validate
from astra.retrieval_fixture import CHECK, DEV, QUERIES, snapshot
from astra.retrieval_labels import EXPECTED
from astra.task_analyzer import analyze


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.files = snapshot("small")
        self.engine = Search(RepositoryIndex(self.files))
        self.tools = ReadTools(self.engine, QUERIES["R03"][1], DEFAULT, "compact")

    def test_task_tokens(self):
        self.assertEqual(analyze("OrderID order_id"), {"order", "id"})
        with self.assertRaisesRegex(AstraError, "invalid_query"):
            analyze("x"*513)

    def test_stable_ranking(self):
        other = Search(RepositoryIndex(dict(reversed(list(self.files.items())))))
        for method in METHODS:
            a = self.engine.rank("price", method)
            self.assertTrue(a[0].reasons)
            self.assertEqual(a, other.rank("price", method))

    def test_unknown_method(self):
        with self.assertRaisesRegex(AstraError, "unknown_method"):
            self.engine.rank("price", "missing")

    def test_bm25_penalizes_length(self):
        engine = Search(RepositoryIndex({"src/a.py": "# price many extra words",
                                         "src/b.py": "# price"}))
        self.assertEqual(engine.rank("price", "bm25")[0].path, "src/b.py")

    def test_budgets_and_omissions(self):
        for profile, limit in BUDGETS.items():
            ctx = pressure(profile)
            self.assertLessEqual(ctx["bytes"], limit)
            self.assertEqual(ctx["status"], "ready" if profile == "standard" else "partial")

    def test_no_truncation_of_oversized_definition(self):
        engine = Search(RepositoryIndex({"src/a.py": "def cost():\n    return '" + "é"*17000 + "'"}))
        ctx = build(engine.index, "cost", engine.rank("cost"), "standard")
        self.assertEqual(ctx["evidence"], [])
        self.assertEqual(ctx["status"], "partial")

    def test_long_file_snippet(self):
        index = RepositoryIndex(snapshot("medium"))
        engine = Search(index)
        ctx = build(index, "shop line_price", engine.rank("shop line_price"), "micro")
        validate(index, ctx)
        text = str(ctx["evidence"])
        self.assertIn("def line_price(product_price", text)
        self.assertNotIn("discount_band_159", text)

    def test_tampered_provenance(self):
        ctx = self.tools.context()
        ctx["evidence"][0]["snippets"][0]["text"] = "made up"
        with self.assertRaises(AstraError):
            validate(self.engine.index, ctx)

    def test_bounded_tools(self):
        schemas = {row["function"]["name"] for row in self.tools.schemas()}
        self.assertEqual(schemas, {"search_symbols", "search_code", "get_callers",
                                   "get_dependencies", "rank_files", "build_context"})
        for name, payload in (("search_symbols", '{"name":"line_price"}'),
                              ("search_code", '{"query":"line_price"}')):
            result = self.tools.dispatch(ToolCall("search", name, payload))
            self.assertTrue(1 <= len(result["data"]["matches"]) <= 10)

    def test_denied_calls(self):
        for name, args in (("rank_files", '{"path":"src/x.py"}'), ("git_diff", "{}"),
                           ("get_callers", '{"path":"../file"}'), ("run_tests", "{}")):
            self.assertFalse(self.tools.dispatch(ToolCall("deny", name, args))["ok"])

    def test_full_request_exact_and_one_byte_over(self):
        def wire(task):
            req = Request((Message("system", self.tools.instructions), Message("user", task)),
                          self.tools.schemas())
            return len(encode(req.wire(True)))
        task = "é" + "x"*(65536-wire("é"))
        self.assertEqual(wire(task), 65536)
        backend = Mock()
        backend.stream.return_value = Completion(Message("assistant", "done"), "stop", Usage(1, 1))
        self.assertEqual(run(backend, self.tools, task).context.max_request_bytes, 65536)
        with self.assertRaisesRegex(AstraError, "context_limit"):
            run(backend, self.tools, task+"x")
        self.assertEqual(backend.stream.call_count, 1)

    def test_investigation(self):
        report = investigate(self.tools)
        self.assertEqual((report["steps"], report["calls"]), (5, 4))
        self.assertIn("src/shop/pricing.py:3-5", report["answer"])
        self.assertFalse(self.tools.mutable)

    def test_no_match(self):
        result = project("investigate", key="R12")
        self.assertEqual((result["answer"], result["calls"]), ("no_match", 1))

    def test_registered_tasks_only(self):
        with self.assertRaisesRegex(AstraError, "unknown_task"):
            project("search", key="unlisted")

    def test_separate_splits_and_labels(self):
        self.assertFalse(set(DEV) & set(CHECK))
        self.assertEqual((len(DEV), len(CHECK)), (12, 6))
        self.assertEqual(set(QUERIES), set(EXPECTED))
        for key in QUERIES:
            for path, a, b in mandatory(self.files, key):
                self.assertTrue(0 < a <= b <= len(self.files[path].splitlines()))

    def test_file_hit_is_not_context_coverage(self):
        metrics = score(["a"], [{"path": "a", "snippets": [{"start": 1, "end": 3}]}],
                        [("a", 2, 4)])
        self.assertEqual((metrics["recall5"], metrics["coverage"]), (1, 0))
        self.assertEqual(metrics["precision5"], .2)
        self.assertEqual(score([], [], []), {"abstained": True})

    def test_eval_matrix(self):
        report = evaluate(details=True)
        self.assertEqual(report["comparisons"], 216)
        self.assertTrue(report["meets_targets"])
        self.assertEqual(len(report["rows"]), 216)
        self.assertEqual(report["summary"]["check"][DEFAULT]["compact"]["positives"], 5)
        self.assertEqual(report["summary"]["all"][DEFAULT]["compact"]["abstentions"], 2)
        self.assertIsNone(report["model_score"])
