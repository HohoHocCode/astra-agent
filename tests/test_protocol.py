import unittest
from copy import deepcopy

from astra.diagnostics import Snapshot, dry_run, safe_summary
from astra.mock import USAGE
from astra.protocol import (
    AstraError, Completion, Message, Request, ToolCall, Usage,
    encode, parse_object,
)


class ProtocolTests(unittest.TestCase):
    def test_json_is_strict(self):
        for data in (b"\xff", "[]", "missing", '{"a":true,"a":false}', '{"a":NaN}',
                     '{"a":Infinity}', '{"a":1e999}', '{"a":{"b":0,"b":1}}'):
            with self.subTest(data=data), self.assertRaises(AstraError):
                parse_object(data)
        with self.assertRaises(AstraError):
            encode({"value": float("nan")})

    def test_request_and_reasoning_modes(self):
        msg = Message("user", "Xin chào")
        normal = Request((msg,)).wire(False)
        self.assertFalse(normal["enable_thinking"])
        self.assertNotIn("stream_options", normal)
        self.assertNotIn("reasoning_effort", normal)
        stream = Request((msg,), think=True, max_tokens=500, tool_choice="none").wire(True)
        self.assertEqual(stream["stream_options"], {"include_usage": True})
        self.assertTrue(stream["enable_thinking"])
        self.assertEqual(stream["reasoning_effort"], "xhigh")
        self.assertEqual(stream["tool_choice"], "none")
        self.assertEqual(stream["max_tokens"], 500)
        self.assertIn("Xin chào".encode(), encode(stream))

    def test_invalid_messages_and_budget(self):
        for request in (Request(()), Request((Message("other", "x"),)),
                        Request((Message("user", "a"),), max_tokens=-1),
                        Request((Message("user", "a"),), max_tokens=True),
                        Request((Message("user", "a"),), max_tokens=3073),
                        Request((Message("user", "a"),), max_tokens=12289, think=True),
                        Request((Message("user", "a"),), max_tokens=65537)):
            with self.assertRaises(AstraError):
                request.wire(False)

    def test_tool_replies_must_cover_calls_exactly_once(self):
        first, second = ToolCall("a", "one", "{}"), ToolCall("b", "two", "{}")
        pair = Message("assistant", calls=(first, second))
        a, b = Message("tool", "1", tool_call_id="a"), Message("tool", "2", tool_call_id="b")
        valid = Request((pair, b, a)).wire(False)
        self.assertEqual(valid["messages"][1]["tool_call_id"], "b")
        for rows in ((a,), (pair,), (pair, a, a), (pair, a, Message("user", "next")),
                     (Message("assistant", calls=(first, first)),)):
            with self.assertRaises(AstraError):
                Request(rows).wire(False)

    def test_usage_details_and_missing_optional_measurements(self):
        self.assertEqual(Usage.read(USAGE), Usage(24, 8, 6, 2))
        self.assertEqual(Usage.read(dict(prompt_tokens=3, completion_tokens=2, total_tokens=5)),
                         Usage(3, 2, None, None))

    def test_invalid_usage(self):
        for name, value in (("total_tokens", 31), ("completion_tokens", -1),
                            ("prompt_tokens", True),
                            ("prompt_tokens_details", {"cached_tokens": 25}),
                            ("completion_tokens_details", {"reasoning_tokens": 9})):
            usage = deepcopy(USAGE)
            usage[name] = value
            with self.assertRaises(AstraError):
                Usage.read(usage)

    def test_logging_allowlist(self):
        token = "private-synthetic-marker"
        call = ToolCall(token, token, '{"key":"private-synthetic-marker"}')
        msg = Message("assistant", token, (call,))
        result = Completion(msg, "tool_calls", Usage(1, 2), token)
        for value in (repr(result), repr(Request((msg,))), repr(safe_summary(result)),
                      repr(safe_summary(AstraError(token, 401)))):
            self.assertNotIn(token, value)
        self.assertEqual(safe_summary(AstraError(token, 401)), {"result": "error", "http_status": 401})


class DryRunTests(unittest.TestCase):
    def test_missing_data_never_authorizes_a_launch(self):
        report = dry_run(Snapshot())
        self.assertFalse(report["live_launch_permitted"])
        self.assertEqual({item["status"] for item in report["checks"].values()}, {"unknown"})
        self.assertEqual(report["supervisor"]["state"], "incomplete")

    def test_partial_dry_run_separates_unknown_from_blocked(self):
        report = dry_run(Snapshot(available_gib=2.15, c_free_gib=36, d_free_gib=92))
        self.assertEqual(report["blocked"], ["available_gib"])
        self.assertIn("gpu_temp_c", report["unknown"])
        self.assertEqual(report["supervisor"]["next"], "resolve_host_limits")
        self.assertFalse(report["live_launch_permitted"])

    def test_boundaries_do_not_relax_guard(self):
        fields = {"available_gib": (5.85, 5.849), "c_free_gib": (6.2, 6.19),
                  "d_free_gib": (15.001, 15), "commit_margin_gib": (4.001, 4),
                  "gpu_temp_c": (73, 74), "vram_used_mib": (160, 161),
                  "gpu_busy_percent": (0, 1), "ac_connected": (True, False),
                  "port_free": (True, False)}
        for key, (ok, blocked) in fields.items():
            with self.subTest(key=key):
                self.assertEqual(dry_run(Snapshot(**{key: ok}))["checks"][key]["status"], "pass")
                self.assertEqual(dry_run(Snapshot(**{key: blocked}))["checks"][key]["status"],
                                 "blocked")
        self.assertFalse(dry_run(Snapshot(**{k: v[0] for k, v in fields.items()}))
                         ["live_launch_permitted"])

    def test_bad_measurements_are_not_ready(self):
        report = dry_run(Snapshot(available_gib=float("inf"), gpu_temp_c=float("nan"),
                                  ac_connected=1, vram_used_mib=False))
        for key in ("available_gib", "gpu_temp_c", "ac_connected", "vram_used_mib"):
            self.assertEqual(report["checks"][key]["status"], "invalid")
