"""Tests for lexical intent and bounded statement extraction."""
import unittest

from astra.context_candidates import MAX_UNITS, _forms, _overlap, collect, statements
from astra.context_intent import interpret
from astra.protocol import AstraError
from astra.relevance import Hit
from astra.repository_index import RepositoryIndex
from astra.task_analyzer import tokens

PATH = "src/warehouse.py"


def units(body, query="Explain release_stock"):
    index = RepositoryIndex({PATH: body})
    return statements(index, PATH, interpret(query))[0]


class IntentTests(unittest.TestCase):
    def test_identifies_an_exact_underscored_name(self):
        q = interpret("Which helper calls release_stock?")
        self.assertIn("release_stock", q.exact)
        self.assertIn("caller", q.kinds)
        self.assertTrue({"release", "stock"} <= q.words)

    def test_qualified_camel_case(self):
        q = interpret("Where is StockKeeper.reserveOne defined?")
        self.assertTrue({"stockkeeper", "reserveone"} <= q.exact)
        self.assertIn("definition", q.kinds)

    def test_multiple_intents(self):
        q = interpret("Which tests fail if an import changes?")
        self.assertTrue({"test", "bug", "dependency", "impact"} <= q.kinds)

    def test_vietnamese_impact_and_errors(self):
        q = interpret("Thay đổi release_stock ảnh hưởng hàm gọi và kiểm thử lỗi nào?")
        self.assertTrue({"caller", "test", "impact", "bug"} <= q.kinds)

    def test_vietnamese_definition(self):
        self.assertIn("definition", interpret("Hàm release_stock được định nghĩa ở đâu?").kinds)

    def test_callee_and_explanation(self):
        self.assertTrue({"callee", "explain"} <= interpret("Explain the methods called by issue").kinds)

    def test_literal_error(self):
        self.assertIn("unknown SKU", interpret('Why does it raise "unknown SKU"?').quotes)

    def test_general_fallback(self):
        self.assertEqual(interpret("warehouse policy").kinds, {"general"})

    def test_invalid_questions(self):
        for q in ("", "   ", "-refresh", "line\nbreak", "x" * 513):
            with self.subTest(q=q[:12]), self.assertRaises(AstraError):
                interpret(q)


class StructureTests(unittest.TestCase):
    def test_local_term_map_respects_the_analyzer(self):
        query = "categories flags parties class glass status chỉ_số dữ_liệu Straße teaBox"
        terms = frozenset(tokens(query))
        forms = _forms(terms)
        for raw in ("sendCategories(flags)", "party;parties;partys", "glass class mass",
                    "status = statuses", "Straße CHỈ_SỐ dữ_liệu", "teaBox 111 thé",
                    "flagsExtra 123class hidden_categories_xx", "zz", "SS"):
            with self.subTest(raw=raw):
                self.assertEqual(_overlap(raw, forms), terms.intersection(tokens(raw)))

    def test_sparse_scan_keeps_inflections_quotes_and_camel_case(self):
        src = "categories = 1\nsendBox = 2\nnote = 'đã trả'\nother = 0"
        idx = RepositoryIndex({PATH: src})
        q = interpret("category box 'đã trả'")
        sparse, _ = statements(idx, PATH, q, sparse=True)
        self.assertEqual([u.start for u in sparse], [1, 2, 3])
        self.assertTrue(sparse[-1].literal)

    def test_decorated_async_method(self):
        body = "class Shop:\n    @classmethod\n    async def reserve(cls):\n        return 7"
        rows = units(body)
        self.assertEqual([(r.role, r.owner, r.start, r.end) for r in rows],
                         [("class", "Shop", 1, 1), ("definition", "Shop.reserve", 2, 3),
                          ("return", "Shop.reserve", 4, 4)])

    def test_multiline_header_and_call(self):
        rows = units("def buy(\n    amount,\n):\n    return reserve(\n        amount,\n    )")
        self.assertEqual(rows[-1].head, (1, 3))
        self.assertEqual((rows[-1].start, rows[-1].end), (4, 6))
        self.assertEqual(rows[-1].calls, {"reserve"})

    def test_one_line_function(self):
        rows = units("def buy(): return 4")
        self.assertEqual({r.role for r in rows}, {"definition", "return"})
        self.assertTrue(all(r.start == r.end == 1 for r in rows))

    def test_nested_scope(self):
        rows = units("def outer():\n    def nested():\n        return 3\n    return nested()")
        self.assertEqual([r.owner for r in rows], ["outer", "outer.nested", "outer.nested", "outer"])

    def test_alias_import_and_assignment(self):
        rows = units("from utils import reserve as hold\nLIMIT: int = 3\nresult = hold(LIMIT)")
        self.assertEqual([r.role for r in rows], ["import", "assign", "assign"])
        self.assertTrue({"hold", "reserve"} <= rows[0].names)
        self.assertIn("hold", rows[-1].calls)

    def test_multiline_guard(self):
        rows = units("if (\n    ok\n):\n    raise ValueError('bad')")
        self.assertEqual(rows[-1].guard, (1, 3))
        self.assertEqual(rows[-1].role, "error")

    def test_except_and_finally(self):
        rows = units("try:\n    reserve()\nexcept KeyError:\n    raise\nfinally:\n    close()")
        self.assertEqual(rows[3].guard, (3, 3))
        self.assertEqual(rows[-1].role, "call")

    def test_visit_all_branches_once_in_order(self):
        body = ("try:\n    for item in items:\n        if item:\n            act()\n"
                "        else:\n            fail()\n    else:\n        done()\n"
                "except* ValueError:\n    raise\nelse:\n    ok()\nfinally:\n    close()")
        self.assertEqual([u.start for u in units(body)], [1, 2, 3, 4, 6, 8, 9, 10, 12, 14])

    def test_match_cases(self):
        rows = units("match units:\n    case 1:\n        reserve()\n    case _:\n        raise KeyError")
        self.assertEqual([u.start for u in rows], [1, 3, 5])

    def test_relevant_quoted_message(self):
        rows = units("raise KeyError('SKU went missing')", 'Investigate "SKU went missing"')
        self.assertTrue(rows[0].literal)

    def test_small_statements_in_a_long_literal(self):
        body = "LABELS = (\n" + "    'stock',\n" * 40 + ")"
        rows = units(body)
        self.assertEqual(rows[0].start, 1)
        self.assertEqual(rows[-1].end, 42)
        self.assertTrue(all(u.end - u.start < 18 for u in rows))

    def test_assertion_marker(self):
        self.assertEqual(units("assert valid(item)")[0].role, "assert")

    def test_unicode_is_not_a_physical_linebreak(self):
        rows = units("LABEL = 'a\u2028b'\nassert LABEL")
        self.assertEqual([u.start for u in rows], [1, 2])

    def test_no_executable_imports(self):
        rows = units("raise RuntimeError('never run')\nimport never_import_this_module")
        self.assertEqual(len(rows), 2)

    def test_empty_module(self):
        self.assertEqual(units("# just a comment\n"), [])

    def test_scan_limit_visible(self):
        index = RepositoryIndex({PATH: "x = 1\n" * (MAX_UNITS + 1)})
        rows, clipped = collect(index, [Hit(PATH, 1, ())], interpret("release_stock"))
        self.assertEqual(len(rows), MAX_UNITS)
        self.assertEqual(clipped, (PATH,))

    def test_top_five_only(self):
        files = {f"src/pkg{i}.py": "SKU = 42" for i in range(6)}
        hits = [Hit(p, 1, ()) for p in files]
        rows, _ = collect(RepositoryIndex(files), hits, interpret("SKU"))
        self.assertEqual(len(rows), 5)
        self.assertNotIn(hits[-1].path, {r.path for r in rows})

    def test_unknown_path(self):
        with self.assertRaisesRegex(AstraError, "path_not_available"):
            statements(RepositoryIndex({PATH: "pass"}), "src/other.py", interpret("other"))
