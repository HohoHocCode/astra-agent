import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from astra.fixture import Project, sample_project
from astra.protocol import AstraError, ToolCall, encode
from astra.tools import Registry


FILES = {"doc.txt": "one\nTiếng Việt\nthree\n", "src/jobs.py": "print('one')\n"}
READ = frozenset({"list_directory", "file_metadata", "get_project_structure",
                  "search_text", "read_file"})


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.tools = Registry(Project(FILES, {}), READ)

    def invoke(self, name, **kwargs):
        result = self.tools.dispatch(ToolCall("id", name, encode(kwargs).decode()))
        self.assertGreaterEqual(result["elapsed_ms"], 0)
        self.assertFalse(result["truncated"])
        return result

    def test_inventory_and_paths(self):
        names = [item["function"]["name"] for item in self.tools.schemas()]
        self.assertEqual(set(names), READ)
        self.assertEqual(self.invoke("get_project_structure")["data"]["paths"], sorted(FILES))
        self.assertEqual(self.invoke("list_directory", path=".")["data"]["entries"],
                         ["doc.txt", "src/"])
        self.assertEqual(self.invoke("list_directory", path="src")["data"]["entries"], ["jobs.py"])

    def test_utf8_bytes_and_one_based_range(self):
        info = self.invoke("file_metadata", path="doc.txt")["data"]
        self.assertEqual(info["bytes"], len(FILES["doc.txt"].encode()))
        self.assertEqual(info["lines"], 3)
        data = self.invoke("read_file", path="doc.txt", start=2, end=30)["data"]
        self.assertEqual(data, {"path": "doc.txt", "start": 2, "end": 3,
                                "lines": ["Tiếng Việt", "three"]})
        for start, end in ((-1, 1), (0, 1), (4, 5), (2, 1), (1, 51)):
            result = self.invoke("read_file", path="doc.txt", start=start, end=end)
            self.assertEqual(result["error"], "line_range")

    def test_literal_search_location(self):
        hits = self.invoke("search_text", query="Việt")["data"]["matches"]
        self.assertEqual(hits, [{"path": "doc.txt", "line": 2, "text": "Tiếng Việt"}])
        self.assertEqual(self.invoke("search_text", query=".*")["data"]["matches"], [])

    def test_unlisted_paths_never_hit_disk(self):
        with patch("builtins.open", side_effect=AssertionError("unexpected I/O")), \
             patch("pathlib.Path.open", side_effect=AssertionError("unexpected I/O")):
            for name in ("../doc.txt", "./doc.txt", "/doc.txt", "X:/doc.txt", ".git/config",
                         "doc.txt:stream", "src\\jobs.py", "//host/share", "DOC.TXT", "x\x00"):
                self.assertEqual(self.invoke("file_metadata", path=name)["error"],
                                 "path_not_available")

    def test_closed_schema_and_type_checks(self):
        for body in ({"path": "doc.txt", "start": 1},
                     {"path": "doc.txt", "start": True, "end": 2},
                     {"path": "doc.txt", "start": 1.0, "end": 2},
                     {"path": "doc.txt", "start": 1, "end": 2, "extra": "x"}):
            self.assertEqual(self.invoke("read_file", **body)["error"], "invalid_arguments")
        self.assertFalse(self.invoke("search_text", query="  ")["ok"])
        self.assertFalse(self.invoke("search_text", query="a" * 161)["ok"])

    def test_permissions_are_checked_at_dispatch(self):
        self.assertEqual(self.invoke("git_log")["error"], "permission_denied")
        for name in ("write_file", "terminal", "delete", "git_push", "not_registered"):
            self.assertEqual(self.invoke(name)["error"], "unknown_tool")
        empty = Registry(Project(FILES, {}), frozenset())
        self.assertEqual(empty.schemas(), ())
        self.assertEqual(empty.dispatch(ToolCall("a", "read_file", "{}"))["error"],
                         "permission_denied")
        with self.assertRaisesRegex(AstraError, "invalid_permission"):
            Registry(Project(FILES, {}), frozenset({"shell"}))

    def test_oversize_results_return_bounded_valid_json(self):
        repo = Project({"doc": "text" * 1000}, {})
        tools = Registry(repo, READ, output_limit=256)
        result = tools.dispatch(ToolCall("a", "read_file", '{"path":"doc","start":1,"end":1}'))
        self.assertLessEqual(len(encode(result)), 256)
        self.assertTrue(result["truncated"])
        self.assertEqual(result["error"], "output_limit")
        self.assertNotIn("data", result)


class ProjectTests(unittest.TestCase):
    def test_git_snapshot_is_local_and_cleaned_before_use(self):
        with tempfile.TemporaryDirectory() as parent:
            # A user's GIT_DIR must not redirect fixture initialization.
            with patch.dict(os.environ, {"GIT_DIR": str(Path(parent) / "wrong")}), \
                 patch("tempfile.tempdir", parent):
                project = sample_project()
            self.assertEqual(list(Path(parent).iterdir()), [])
        with self.assertRaises(TypeError):
            project.files["doc"] = "mutated"
        tools = Registry(project, frozenset({"git_status", "git_diff", "git_log"}))
        with patch("subprocess.run", side_effect=AssertionError("unexpected Git invocation")):
            for name, expected in (("git_log", "Set the initial worker count"),
                                   ("git_diff", "-workers = 2"),
                                   ("git_status", " M config/jobs.toml")):
                result = tools.dispatch(ToolCall("a", name, "{}"))
                self.assertEqual(result["data"]["exit_code"], 0)
                self.assertIn(expected, result["data"]["output"])
            bad = tools.dispatch(ToolCall("b", "git_log", '{"args":["--all"]}'))
            self.assertEqual(bad["error"], "invalid_arguments")

    def test_missing_git_is_an_explicit_failure(self):
        with patch("shutil.which", return_value=None):
            with self.assertRaisesRegex(AstraError, "git_unavailable"):
                sample_project()

    def test_failed_git_removes_only_its_fixture(self):
        with tempfile.TemporaryDirectory() as parent:
            marker = Path(parent) / "keep.txt"
            marker.write_text("keep", encoding="utf-8")
            with patch("tempfile.tempdir", parent), patch("subprocess.run", side_effect=OSError):
                with self.assertRaisesRegex(AstraError, "fixture_git_failed"):
                    sample_project()
            self.assertEqual(list(Path(parent).iterdir()), [marker])
