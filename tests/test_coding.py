import json
import os
import subprocess
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from astra import _calc_suite as suite
from astra.agent import drive, run
from astra.coding import LIMITS, TASKS, _handler, _script, verify
from astra.editing import EditRegistry, GRANTS, _run_suite
from astra.fixture import Project
from astra.mock import MockBackend
from astra.protocol import AstraError, ToolCall
from astra.tools import Registry
from test_agent import Sequence, calls


def invoke(tools, name, **args):
    return tools.dispatch(ToolCall("step", name, json.dumps(args)))


def plan(tools, path="calc.py", expected="    return a - b", replacement="    return a + b"):
    return invoke(tools, "preview_patch", path=path, expected=expected, replacement=replacement)


def apply(tools):
    ticket = plan(tools)["data"]["patch_id"]
    return invoke(tools, "apply_patch", patch_id=ticket)


class EditingTests(unittest.TestCase):
    def test_only_the_five_grants_and_no_workspace_input(self):
        with EditRegistry() as tools:
            self.assertEqual({s["function"]["name"] for s in tools.schemas()}, GRANTS)
            self.assertEqual(invoke(tools, "git_diff")["error"], "permission_denied")
            self.assertEqual(invoke(tools, "shell")["error"], "unknown_tool")
            self.assertEqual(invoke(tools, "run_tests", suite_name="combine",
                                    command="ignored")["error"], "invalid_arguments")
        self.assertTrue(tools.cleaned_up)
        with self.assertRaisesRegex(AstraError, "fixture_closed"):
            tools.snapshot()
        with self.assertRaisesRegex(AstraError, "invalid_permission"):
            Registry(Project({}, {}), GRANTS)

    def test_reject_unlisted_paths_lines_and_commands(self):
        with EditRegistry() as tools, patch("astra.editing.subprocess.run") as child:
            for path in ("../calc.py", "/calc.py", r"..\calc.py", "calc.py:stream", "CALC.py"):
                self.assertEqual(plan(tools, path=path)["error"], "path_not_available")
            self.assertEqual(plan(tools, expected="stale")["error"], "stale_line")
            self.assertEqual(plan(tools, replacement="    return a + b\npass")["error"],
                             "replacement_denied")
            self.assertEqual(invoke(tools, "run_tests", suite_name="other")["error"],
                             "suite_denied")
            child.assert_not_called()
            self.assertEqual(tools.snapshot(), suite.ORIGINAL)

    def test_preview_is_read_only_scoped_and_superseded(self):
        with EditRegistry() as first, EditRegistry() as other:
            ticket = plan(first)["data"]["patch_id"]
            second = plan(first)["data"]["patch_id"]
            self.assertNotEqual(ticket, second)
            for tools, value in ((other, second), (first, ticket), (first, second)):
                self.assertEqual(invoke(tools, "apply_patch", patch_id=value)["error"],
                                 "invalid_patch")
                self.assertEqual(tools.snapshot(), suite.ORIGINAL)

    def test_changed_file_is_never_overwritten(self):
        with EditRegistry() as tools:
            ticket = plan(tools)["data"]["patch_id"]
            tools._file.write_bytes(b"external change")
            self.assertEqual(invoke(tools, "apply_patch", patch_id=ticket)["error"],
                             "fixture_changed")
            self.assertEqual(invoke(tools, "run_tests", suite_name="combine")["error"],
                             "fixture_changed")
            self.assertEqual(tools.snapshot(), b"external change")

    def test_hard_link_invalidates_preview(self):
        with EditRegistry() as tools:
            ticket = plan(tools)["data"]["patch_id"]
            os.link(tools._file, tools._root / "copy")
            self.assertEqual(invoke(tools, "apply_patch", patch_id=ticket)["error"],
                             "fixture_changed")
            self.assertEqual(tools._file.read_bytes(), suite.ORIGINAL)

    def test_atomic_replace_error_keeps_original(self):
        with EditRegistry() as tools:
            with patch("astra.editing.os.replace", side_effect=OSError):
                with self.assertRaises(OSError):
                    apply(tools)
            self.assertEqual(tools.snapshot(), suite.ORIGINAL)
            self.assertEqual(list(tools._root.iterdir()), [tools._file])

    def test_verified_change_is_also_reverted_on_interruption(self):
        with self.assertRaises(KeyboardInterrupt):
            with EditRegistry() as tools:
                self.assertTrue(apply(tools)["ok"])
                self.assertEqual(tools.snapshot(), suite.ADDITION)
                result = invoke(tools, "run_tests", suite_name="combine")
                self.assertEqual(result["data"]["passed"], 4)
                raise KeyboardInterrupt
        self.assertEqual(tools.rollbacks, 1)
        self.assertTrue(tools.cleaned_up)

    def test_timeout_and_inconsistent_exit_restore_before_return(self):
        for failure, code in [(subprocess.TimeoutExpired("suite", 5), "suite_timeout"),
                              (subprocess.CompletedProcess([], 0, b'{"passed":2,"total":4}'),
                               "invalid_suite_result")]:
            with EditRegistry() as tools:
                apply(tools)
                with patch("astra.editing.subprocess.run", side_effect=[failure]) as child:
                    result = invoke(tools, "run_tests", suite_name="combine")
                self.assertEqual(result["error"], code)
                self.assertEqual(tools.snapshot(), suite.ORIGINAL)
                self.assertEqual(tools.rollbacks, 1)
                self.assertFalse(child.call_args.kwargs["shell"])
                self.assertEqual(child.call_args.kwargs["timeout"], 5)
                self.assertEqual(child.call_args.args[0][1:4], ["-I", "-B", "-S"])

    def test_parent_and_child_both_reject_foreign_bytes(self):
        source = suite.ADDITION + b"\npass\n"
        with self.assertRaisesRegex(AstraError, "unexpected_source"):
            _run_suite(source)
        result = subprocess.run([sys.executable, "-I", "-B", "-S", str(Path(suite.__file__))],
                                input=source, capture_output=True, timeout=5)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b"", b""))

    def test_no_checkpoint_or_batch_on_mutable_project(self):
        with EditRegistry() as tools:
            with self.assertRaisesRegex(AstraError, "mutable_checkpoint"):
                drive(Sequence(), tools, "pause", pause_after=1)
            batch = calls(ToolCall("a", "run_tests", '{"suite_name":"combine"}'),
                          ToolCall("b", "rollback", "{}"))
            with self.assertRaisesRegex(AstraError, "mutable_batch"):
                run(Sequence(batch), tools, "batch")
            self.assertEqual(tools.tests, [])

    def test_script_refuses_unexpected_diff_before_apply(self):
        with self.assertRaisesRegex(AstraError, "unexpected_diff"):
            _script("S07", [{"ok": True, "truncated": False, "data": data} for data in (
                {"lines": ["    return a - b"]}, {"passed": 2, "total": 4},
                {"diff": "unrelated edit", "patch_id": "unused"})])

    def test_verifier_requires_disk_and_fresh_test_evidence(self):
        with EditRegistry() as tools:
            with MockBackend(_handler("S07")) as backend:
                result = run(backend, tools, TASKS["S07"], LIMITS)
            verify("S07", tools, result)
            self.assertEqual(result.context.reused_calls, 0)
            with self.assertRaisesRegex(AstraError, "answer_mismatch"):
                verify("S07", tools, replace(result, answer="wrong"))
            tools.tests.reverse()
            with self.assertRaisesRegex(AstraError, "suite_mismatch"):
                verify("S07", tools, result)
            tools.tests.reverse()
            self.assertTrue(invoke(tools, "rollback")["ok"])
            with self.assertRaisesRegex(AstraError, "disk_mismatch"):
                verify("S07", tools, result)
