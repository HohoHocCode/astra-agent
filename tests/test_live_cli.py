import runpy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from astra.live_inference import LEVELS, SCHEMAS, length, schema
from astra.live_wire import request_from
from astra.protocol import AstraError, Completion, Message, Usage

ROOT = Path(__file__).resolve().parents[1]


class Dummy:
    def __init__(self, answer):
        self.answer = answer
        self.requests = []

    def stream(self, req, callback):
        self.requests.append(req.wire(True))
        callback(self.answer)
        return Completion(Message("assistant", self.answer), "stop", Usage(100, 20, 10, 0))


class CliTests(unittest.TestCase):
    def setUp(self):
        with patch.object(sys, "path", sys.path.copy()):
            self.live = runpy.run_path(str(ROOT / "scripts/live.py"))

    def test_cli_study_indices_are_bounded(self):
        parser = self.live["parser"]()
        args = parser.parse_args(["study", "--arm", "P01", "--index", "1"])
        self.assertEqual(args.split, "dev")
        self.assertEqual(args.budget, 6)
        self.assertEqual(args.arm, ["P01"])

    def test_question_is_text_only(self):
        question = self.live["question"]
        req = question("Tiếng Việt".encode())
        self.assertEqual(req.tools, ())
        self.assertEqual(request_from(req.wire(True)), req)
        for value in (b"", b" ", b"x" * 12289, b"\xff"):
            with self.assertRaises(AstraError):
                question(value)
        self.assertEqual(self.live["display"]("a\033\u202eb\n"), "ab\n")

    def test_schema_repeat_is_identical(self):
        for style in SCHEMAS:
            model = Dummy("cedar maple river garden blue tea")
            self.assertTrue(schema(model, style, 0)["ok"])
            self.assertTrue(schema(model, style, 0, True)["ok"])
            self.assertEqual(model.requests[0], model.requests[1])
            tools = model.requests[0].get("tools", [])
            self.assertEqual(len(tools), 0 if style == "none" else 8)
            if tools:
                self.assertEqual("description" in tools[0]["function"], style == "full")

    def test_intermediate_sizes_are_not_server_token_counts(self):
        for level in LEVELS:
            model = Dummy(f"V853218,R{600000 + level}")
            result = length(model, level)
            self.assertTrue(result["ok"])
            self.assertEqual(result["observed_prompt"], 100)
            self.assertGreater(result["bytes_utf8"], level * 1024)
