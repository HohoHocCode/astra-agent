"""Persistence, bounded context, reuse and session continuation."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from astra.agent import Limits, compact, drive, run
from astra.fixture import Project
from astra.protocol import AstraError, ToolCall, encode
from astra.sessions import MAX_SIZE, list_sessions, resume, start
from astra.tools import Registry
from test_agent import Sequence, answer, calls, tree


class ContextTests(unittest.TestCase):
    def setUp(self):
        self.project = Project({"demo.txt": "cây cam"}, {})
        self.registry = Registry(self.project, frozenset({"get_project_structure", "read_file"}))

    def test_compaction_keeps_evidence_and_error_flags(self):
        for row in ({"ok": False, "truncated": True, "error": "output_limit"},
                    {"ok": True, "truncated": False, "data": {"lines": ["  giữ  nguyên  "]}}):
            original = {**row, "elapsed_ms": 12.34}
            payload = compact(original)
            self.assertEqual(json.loads(payload), row)
            self.assertLess(len(payload.encode()), len(encode(original)))

    def test_wire_budget_checks_full_request_before_stream(self):
        backend = Sequence(calls(tree("first")), answer())
        result = run(backend, self.registry, "Tìm cây cam")
        size = max(len(encode(body)) for body in backend.history)
        self.assertEqual(result.context.max_request_bytes, size)
        self.assertGreater(result.context.tool_bytes_before, result.context.tool_bytes_after)
        limited = Sequence(calls(tree("first")), answer())
        with self.assertRaisesRegex(AstraError, "context_limit"):
            run(limited, self.registry, "Tìm cây cam", Limits(context_bytes=size-1))
        self.assertEqual(len(limited.history), 1)
        self.assertEqual(run(Sequence(calls(tree("first")), answer()), self.registry,
                             "Tìm cây cam", Limits(context_bytes=size)).answer, "done")

    def test_reuse_preserves_call_ids_even_with_reordered_arguments(self):
        a = ToolCall("1", "read_file", '{"path":"demo.txt","start":1,"end":1}')
        b = ToolCall("2", "read_file", '{"end":1, "path":"demo.txt", "start":1}')
        backend = Sequence(calls(a), calls(b), answer())
        with patch.object(self.registry, "dispatch", wraps=self.registry.dispatch) as dispatch:
            result = run(backend, self.registry, "inspect")
            self.assertEqual(dispatch.call_count, 1)
        self.assertEqual(result.context.reused_calls, 1)
        replies = [m for m in backend.history[-1]["messages"] if m["role"] == "tool"]
        self.assertEqual([m["tool_call_id"] for m in replies], ["1", "2"])
        self.assertEqual(replies[0]["content"], replies[1]["content"])
        self.assertNotIn("elapsed_ms", replies[0]["content"])

    def test_errors_are_not_cached(self):
        backend = Sequence(calls(ToolCall("a", "git_log", "{}")),
                           calls(ToolCall("b", "git_log", "{}")), answer())
        with patch.object(self.registry, "dispatch", wraps=self.registry.dispatch) as dispatch:
            result = run(backend, self.registry, "inspect")
            self.assertEqual(dispatch.call_count, 2)
        self.assertEqual(result.context.reused_calls, 0)

    def test_resume_reconstructs_history_budget_cache_and_repeat_count(self):
        initial = Sequence(calls(tree("a")))
        saved = drive(initial, self.registry, "inspect", pause_after=1)
        self.assertEqual(saved.turns[0].reply.reasoning, "")
        second = Sequence(calls(tree("b")), answer())
        with patch.object(self.registry, "dispatch", side_effect=AssertionError("re-dispatch")):
            result = drive(second, self.registry, "inspect", Limits(generated_tokens=8),
                           restored=saved)
        self.assertEqual(result.steps, 3)
        self.assertEqual(result.context.reused_calls, 1)
        self.assertEqual(second.history[0]["messages"][-1]["tool_call_id"], "a")
        self.assertEqual(second.history[1]["max_tokens"], 2)
        with self.assertRaisesRegex(AstraError, "repeat_limit"):
            drive(Sequence(calls(tree("b"))), self.registry, "inspect", Limits(repeats=1),
                  restored=saved)
        with self.assertRaisesRegex(AstraError, "duplicate_tool_id"):
            drive(Sequence(calls(tree("a"))), self.registry, "inspect", restored=saved)

    def test_checkpoint_scope_and_remaining_deadline(self):
        ticks = iter([0, 0, 0, 0, 0, 5])
        saved = drive(Sequence(calls(tree("a"))), self.registry, "inspect",
                      pause_after=1, clock=lambda: next(ticks))
        with self.assertRaisesRegex(AstraError, "checkpoint_scope"):
            drive(Sequence(), self.registry, "other", restored=saved)
        with self.assertRaisesRegex(AstraError, "checkpoint_scope"):
            drive(Sequence(), Registry(self.project, frozenset()), "inspect", restored=saved)
        ticks = iter([100, 101])
        with self.assertRaisesRegex(AstraError, "time_limit"):
            drive(Sequence(), self.registry, "inspect", Limits(seconds=6), restored=saved,
                  clock=lambda: next(ticks))


class SessionTests(unittest.TestCase):
    def test_immutable_resume_and_no_prior_dispatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "sessions"
            self.assertEqual(list_sessions(root)["checkpoints"], [])
            sid = start(root)["session_id"]
            self.assertEqual(list_sessions(root)["checkpoints"], [sid])
            path = root / (sid + ".json")
            raw = path.read_bytes()
            for term in (b"Authorization", b"Bearer", b"reasoning_content", b"api_key", b"port"):
                self.assertNotIn(term, raw)
            seen = []
            original = Registry.dispatch

            def record(registry, call):
                seen.append(call.name)
                return original(registry, call)

            with patch.object(Registry, "dispatch", record):
                report = resume(root, sid)
            self.assertEqual(seen, ["read_file", "git_diff"])
            self.assertTrue(report["verified"])
            self.assertEqual(report["restored_steps"], 2)
            self.assertEqual(report["new_steps"], 3)
            self.assertEqual(report["prompt_tokens"], 120)
            self.assertEqual(path.read_bytes(), raw)

    def test_bad_paths_unknown_versions_and_partial_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for sid in ("../file", "./", "name", "0000000000000000/file"):
                with self.assertRaisesRegex(AstraError, "invalid_session_id"):
                    resume(root, sid)
            sid = "a" * 16
            with self.assertRaisesRegex(AstraError, "session_not_found"):
                resume(root, sid)
            path = root / (sid + ".json")
            for blob in (b"{", b"[]", b"{}",
                         b'{"format":"other","workers":3,"turns":[],"elapsed_seconds":0}',
                         b"x" * (MAX_SIZE + 1)):
                path.write_bytes(blob)
                with self.assertRaises(AstraError):
                    resume(root, sid)

    def test_bad_history_never_reaches_backend(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sid = start(root)["session_id"]
            path = root / (sid + ".json")
            data = json.loads(path.read_bytes())
            data["turns"][1]["assistant"]["tool_calls"][0]["id"] = "wrong"
            path.write_bytes(encode(data))
            with patch("astra.sessions.MockBackend", side_effect=AssertionError("unexpected start")):
                with self.assertRaisesRegex(AstraError, "session_mismatch"):
                    resume(root, sid)

    def test_write_failure_does_not_publish_partial_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch("astra.sessions.os.replace", side_effect=OSError):
                with self.assertRaises(OSError):
                    start(root)
            self.assertEqual(list(root.iterdir()), [])
