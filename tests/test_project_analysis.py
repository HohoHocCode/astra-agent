import unittest

from astra import checkout_suite as suite
from astra.project_analysis import ProjectIndex
from astra.protocol import AstraError


class AnalysisTests(unittest.TestCase):
    def test_direct_and_transitive_impact(self):
        index = ProjectIndex(suite.manifest("quantity"))
        refs = index.find_references("calculate_total")["references"]
        self.assertIn({"path": suite.INVOICE, "line": 4}, refs)
        self.assertNotIn("tests/test_integration.py", [row["path"] for row in refs])
        impact = index.get_impact("calculate_total")
        self.assertIn("tests/test_integration.py", impact["tests"])
        self.assertEqual(impact["source"], sorted(suite.PAIR))
        self.assertEqual(impact["unknown"], [])

    def test_aliases_and_cycles(self):
        index = ProjectIndex({
            "src/a.py": "import b as dep\ndef first(): return dep.second()",
            "src/b.py": "from a import first as f\ndef second(): return f()",
        })
        self.assertEqual(index.get_impact("first")["source"], ["src/a.py", "src/b.py"])
        for symbol, path in (("first", "src/b.py"), ("second", "src/a.py")):
            self.assertEqual(index.find_references(symbol)["references"], [{"path": path, "line": 2}])

    def test_dynamic_or_external_resolution_is_unknown(self):
        for line in ("__import__('a')", "from a import *", "import outside",
                     "getattr(item,'method')()", "def call():\n    import a"):
            with self.subTest(line=line):
                index = ProjectIndex({"src/a.py": "class Order: pass", "src/b.py": line})
                self.assertEqual(index.get_dependencies("src/b.py")["status"], "unknown")
                self.assertEqual(index.get_impact("Order")["unknown"], ["src/b.py"])

    def test_missing_ambiguous_and_malformed(self):
        index = ProjectIndex({"src/a.py": "def price(): pass", "src/b.py": "def price(): pass"})
        with self.assertRaisesRegex(AstraError, "ambiguous_symbol"):
            index.find_definition("price")
        with self.assertRaisesRegex(AstraError, "symbol_not_found"):
            index.find_definition("total")
        with self.assertRaisesRegex(AstraError, "invalid_syntax"):
            ProjectIndex({"src/a.py": "def("})
