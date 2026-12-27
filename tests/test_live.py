"""Offline contract tests. Never touch the installation, local ledger or real hardware."""
import io
import queue
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from astra.live import LiveBackend, _reader
from astra.live_probes import FORCE, PRIMARY, try_probe
from astra.live_wire import clock_row, envelope, frame, request_from, verify_source
from astra.protocol import (
    AstraError, Completion, Message, Request, ToolCall, Usage, encode, parse_object,
)
from astra.responses import from_json

ROOT = Path(__file__).resolve().parents[1]


def reply(value="", *calls):
    return Completion(Message("assistant", value or None, calls),
                      "tool_calls" if calls else "stop", Usage(20, 10, 0, 0))


def lookup(label, identity="one"):
    return ToolCall(identity, "lookup_value", encode({"label": label}).decode())


class Replay:
    def __init__(self, *answers):
        self.answers = iter(answers)
        self.requests = []

    def complete(self, req):
        self.requests.append(req.wire(False))
        return next(self.answers)

    def stream(self, req, callback):
        self.requests.append(req.wire(True))
        result = next(self.answers)
        if result.message.content:
            callback(result.message.content)
        return result


class WireTests(unittest.TestCase):
    def setUp(self):
        self.req = Request((Message("user", "đọc"),), (PRIMARY,), tool_choice=FORCE)

    def test_strict_pipe_round_trip(self):
        for flag in [True, False]:
            self.assertEqual(request_from(parse_object(frame(self.req.wire(flag)))), self.req)
        call = reply("", lookup("alpha"))
        self.assertEqual(from_json(envelope(call)), call)

    def test_duplicate_keys_and_partial_lines_fail_closed(self):
        for raw in [b'{"a":1,"a":2}\n', b'{"a":1}', b'[]\n', b'\xff\n']:
            events = queue.SimpleQueue()
            _reader(io.BytesIO(raw), events)
            self.assertIsNone(events.get_nowait())

    def test_no_extra_parameters_or_changed_modes(self):
        for fields in [dict(url="invalid"), dict(seed=13), dict(model="unregistered"),
                       dict(temperature=.1), dict(stream=1)]:
            with self.assertRaises(AstraError):
                request_from({**self.req.wire(True), **fields})
        with self.assertRaises(AstraError):
            request_from(Request(self.req.messages, think=True).wire(False))

    def test_old_id_cannot_answer_a_new_call(self):
        req = Request((reply("", lookup("alpha")).message, Message("tool", "answer",
                                                                  tool_call_id="two")))
        with self.assertRaisesRegex(AstraError, "unmatched_tool_result"):
            req.wire(False)

    def test_closed_state_machine_and_yield(self):
        backend = LiveBackend()
        with self.assertRaisesRegex(AstraError, "live_state"):
            backend.start()
        backend._state = "verified"
        backend.screen = {"candidate": False}
        with patch.object(backend, "_send") as send:
            with self.assertRaisesRegex(AstraError, "host_busy"):
                backend.start()
            send.assert_not_called()
        backend._pending.put({"type": "error", "code": "yield_gpu"})
        with self.assertRaisesRegex(AstraError, "yield_gpu"):
            backend._read("ready", 1)

    def test_pin_change_refused(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "code").mkdir()
            (root / "code" / "test.py").write_bytes(b"changed")
            with patch("astra.live_wire._MODULES", ["test"]), self.assertRaises(AstraError):
                verify_source(root)

    def test_load_attribution_is_not_total_cpu(self):
        import sys
        with patch.object(sys, "path", sys.path.copy()):
            worker = runpy.run_path(str(ROOT / "scripts" / "boost_worker.py"))
        other = worker["external_busy"](83, {7: 31}, {7: 39, 8: 99}, 1, 16)
        self.assertEqual(other, 33)
        next_count = worker["competing_load"]
        self.assertEqual(next_count(34.9, 22.87, 3), 0)
        self.assertEqual(next_count(40, 30, 3), 4)
        self.assertEqual(next_count(60, 15, 3), 4)

    def test_interrupted_cleanup_waits_but_fails_closed(self):
        import sys
        from types import SimpleNamespace
        from unittest.mock import Mock
        with patch.object(sys, "path", sys.path.copy()):
            worker = runpy.run_path(str(ROOT / "scripts" / "boost_worker.py"))
        check = worker["verify_interrupted"]
        with tempfile.TemporaryDirectory() as tmp, patch("time.sleep"):
            b = SimpleNamespace(save=Mock(), sockets=Mock(side_effect=[[1], [1], []]))
            root = Path(tmp)
            check(b, root, {"active": 0})
            record = b.save.call_args.args[1]
            self.assertEqual((record["initial_listeners"], record["listeners"]), (1, 0))
            for count, active in [(1, 0), (0, 1)]:
                b.sockets = Mock(return_value=[1] * count)
                with self.assertRaisesRegex(AstraError, "interrupted_cleanup_failed"):
                    check(b, root, {"active": active})
            (root / "local_remnant").touch()
            with self.assertRaisesRegex(AstraError, "interrupted_cleanup_failed"):
                check(b, root, {"active": 0})

    def test_timeouts_and_worker_eof(self):
        backend = LiveBackend()
        with self.assertRaisesRegex(AstraError, "worker_timeout"):
            backend._read("test", 0)
        backend._pending.put(None)
        with self.assertRaisesRegex(AstraError, "worker_closed"):
            backend._read("test", 1)

    def test_cpu_resample_stops_on_conflict(self):
        backend = LiveBackend()
        backend._state = "verified"
        backend.screen = {"wait_cpu": True}
        backend._pending.put(dict(type="sample", screen={"candidate": False, "wait_cpu": False}))
        with patch.object(backend, "_send") as sender:
            self.assertEqual(backend.wait_for_cpu(), 1)
            sender.assert_called_once_with("resample")
            with self.assertRaisesRegex(AstraError, "host_busy"):
                backend.start()

    def test_telemetry_must_match(self):
        timing = dict(cache_n=0, prompt_n=20, predicted_n=10, predicted_ms=500,
                      prompt_ms=60, predicted_per_second=20, draft_n=4, draft_n_accepted=3)
        log = dict(prompt=20, generated=10, cached=0, end="stop", tg=20, acc=75, ttft=.1)
        result = reply("", lookup("alpha"))
        row = clock_row(result, timing, log, 96, .7, .2, 8)
        self.assertEqual((row["calls"], row["accepted"]), (1, 3))
        for field in ("cache_n", "predicted_n", "predicted_ms", "draft_n_accepted"):
            with self.assertRaises(AstraError):
                clock_row(result, {**timing, field: 99}, log, 96, .7, .2, 8)


class ProbeTests(unittest.TestCase):
    def test_text_looking_like_call_never_dispatched(self):
        model = Replay(reply('lookup_value("alpha")'))
        self.assertEqual(try_probe(model, "single")["reason"], "tool")

    def test_no_values_before_valid_call(self):
        with patch("astra.live_probes.secrets.token_hex") as draw:
            self.assertFalse(try_probe(Replay(reply("", lookup(2))), "auto")["ok"])
            draw.assert_not_called()

    def test_forced_choice_only_on_first_message(self):
        model = Replay(reply("", lookup("alpha")), reply("fresh"))
        with patch("astra.live_probes.secrets.token_hex", return_value="fresh"):
            self.assertTrue(try_probe(model, "forced")["ok"])
        self.assertEqual(model.requests[0]["tool_choice"], FORCE)
        self.assertNotIn("tool_choice", model.requests[1])
        self.assertEqual(model.requests[1]["messages"][-1]["tool_call_id"], "one")

    def test_parallel_reversed_binding(self):
        for answer in ["A,B", "B,A"]:
            model = Replay(reply("", lookup("alpha"), lookup("beta", "two")), reply(answer))
            with patch("astra.live_probes.secrets.token_hex", side_effect=("B", "A")):
                self.assertEqual(try_probe(model, "parallel")["ok"], answer == "A,B")
            rows = model.requests[-1]["messages"][-2:]
            self.assertEqual([r["tool_call_id"] for r in rows], ["two", "one"])

    def test_retry_must_use_fresh_id(self):
        model = Replay(reply("", lookup("alpha")), reply("", lookup("alpha")))
        self.assertEqual(try_probe(model, "recover")["reason"], "binding")

    def test_json_must_be_an_integer(self):
        for response in ['{"result":"542"}', '{"result":542.0}', '{"result":542}']:
            self.assertEqual(try_probe(Replay(reply(response)), "json")["ok"],
                             response == '{"result":542}')

    def test_successful_seeded_argument_repair(self):
        model = Replay(reply("", lookup("alpha")), reply("fresh"))
        with patch("astra.live_probes.secrets.token_hex", return_value="fresh"):
            self.assertTrue(try_probe(model, "invalid")["ok"])
        self.assertEqual(model.requests[0]["messages"][-1]["tool_call_id"], "fixture_invalid")
