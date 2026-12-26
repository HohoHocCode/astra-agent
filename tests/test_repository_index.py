import unittest

from astra.dependency_graph import Graph
from astra.protocol import AstraError
from astra.repository_index import RepositoryIndex
from astra.retrieval_fixture import SIZES, snapshot


class IndexTests(unittest.TestCase):
    def test_exact_sizes(self):
        for scale, count in SIZES.items():
            files = snapshot(scale)
            index = RepositoryIndex(files)
            self.assertEqual(len(index.modules), count)
            self.assertEqual(index.size, sum(len(v.encode()) for v in files.values()))
            self.assertEqual(index.kinds["pyproject.toml"], "config")
            self.assertEqual(index.kinds["src/parcel/pricing.py"], "source")
            self.assertEqual(index.kinds["tests/test_stock.py"], "test")

    def test_invalid_names(self):
        for path in ("src/../x.py", "/src/a.py", "tests/a.py/b.py", "src/a.txt", "src/a.py:stream"):
            with self.assertRaisesRegex(AstraError, "path_not_available"):
                RepositoryIndex({path: ""})

    def test_duplicate_modules(self):
        for other in ("src/Shop.py", "src/shop/__init__.py"):
            with self.assertRaisesRegex(AstraError, "ambiguous_module"):
                RepositoryIndex({"src/shop.py": "", other: ""})

    def test_file_byte_boundary(self):
        body = "#" + "é"*32767 + "\n"
        self.assertEqual(RepositoryIndex({"src/x.py": body}).size, 65536)
        with self.assertRaisesRegex(AstraError, "snapshot_limit"):
            RepositoryIndex({"src/x.py": body + "\n"})

    def test_project_byte_boundary(self):
        files = {f"src/f{i}.py": "#"*65536 for i in range(32)}
        self.assertEqual(RepositoryIndex(files).size, 2*1024*1024)
        with self.assertRaisesRegex(AstraError, "snapshot_limit"):
            RepositoryIndex({**files, "src/extra.py": "x"})

    def test_project_count_boundary(self):
        with self.assertRaisesRegex(AstraError, "snapshot_limit"):
            RepositoryIndex({f"src/mod_{n}.py": "" for n in range(129)})

    def test_no_execution(self):
        index = RepositoryIndex({"src/a.py": "raise RuntimeError()"})
        self.assertIn("src/a.py", index.unknown)

    def test_snapshot_copy_and_digest(self):
        files = snapshot("small")
        index = RepositoryIndex(files)
        index.assert_same(dict(reversed(list(files.items()))))
        files["src/shop/cart.py"] = "changed"
        with self.assertRaisesRegex(AstraError, "snapshot_changed"):
            index.assert_same(files)
        with self.assertRaises(TypeError):
            index.files["src/extra.py"] = ""

    def test_bad_syntax(self):
        with self.assertRaisesRegex(AstraError, "invalid_syntax"):
            RepositoryIndex({"src/bad.py": "def incomplete("})

    def test_decorated_method(self):
        code = "class Order:\n    @classmethod\n    async def read(cls):\n        return 1\n"
        index = RepositoryIndex({"src/query.py": code})
        method = index.symbols["src/query.py"][1]
        self.assertEqual((method.name, method.start, method.end), ("Order.read", 2, 4))

    def test_relative_and_absolute(self):
        files = {"src/a/common.py": "def cost(): pass", "src/b/common.py": "def cost(): pass",
                 "src/a/jobs.py": "from .common import cost as aliased\naliased()",
                 "src/b/jobs.py": "import b.common\nb.common.cost()"}
        graph = Graph(RepositoryIndex(files))
        for package in ("a", "b"):
            self.assertEqual(graph.callers[f"src/{package}/common.py", "cost"],
                             [(f"src/{package}/jobs.py", 2)])

    def test_dynamic_and_shadowed_calls(self):
        files = {"src/a.py": "def read(): pass",
                 "src/b.py": "from a import read\ndef f(read):\n    read()\ngetattr(other, attr)()"}
        index = RepositoryIndex(files)
        graph = Graph(index)
        self.assertIn("src/b.py", index.unknown)
        self.assertEqual(graph.callees["src/b.py"], [])

    def test_cycle_terminates(self):
        graph = Graph(RepositoryIndex({"src/a.py": "import b", "src/b.py": "import a",
                                       "src/c.py": "import a"}))
        self.assertEqual(graph.cycles(), ["src/a.py", "src/b.py"])
        self.assertEqual(graph.walk("src/b.py", 8), ["src/a.py", "src/c.py"])
        self.assertEqual(graph.walk("src/c.py", 1, reverse=False), ["src/a.py"])
        with self.assertRaisesRegex(AstraError, "invalid_depth"):
            graph.walk("src/a.py", 9)
