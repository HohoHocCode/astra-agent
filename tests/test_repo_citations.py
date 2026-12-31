"""Offline checks for the v3 reply contract, CLI and explicit live gate."""
from contextlib import nullcontext
import hashlib
import io
import json
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from astra.context_builder_v3 import build
from astra.live_wire import request_from
from astra.protocol import CONTEXT, MODEL, AstraError, Completion, Message, Usage
from astra.repo_citations import REPLY_LIMIT, display, envelope, request, verify_reply
from astra.repo_provider import project_from_files
from astra.repo_samples import fixture

ROOT = Path(__file__).resolve().parents[1]
QUERY = "Hàm nào gọi validate_pear?"


def script(name):
    with patch.object(sys, "path", sys.path.copy()):
        return runpy.run_path(str(ROOT / "scripts" / name))


def reply(labels, body="accept_pear gọi validate_pear.", status="answer"):
    return json.dumps(dict(status=status, answer=body, citations=labels))


class ReplyTests(unittest.TestCase):
    def setUp(self):
        self.project = fixture()
        self.brief, self.loc = build(self.project, QUERY, "bm25")
        self.digest = envelope(self.brief)["sha256"]
        self.call = next(k for k, (p, a, b) in self.loc.items()
                         if p == "src/orchard/intake.py" and a <= 4 <= b)

    def verify(self, raw):
        return verify_reply(self.project, QUERY, "bm25", self.digest, raw)

    def test_select_only_cited_locations_and_require_semantic_review(self):
        result = self.verify(reply([self.call]).encode())
        p, a, z = self.loc[self.call]
        self.assertEqual(result["citations"], [dict(path=p, start=a, end=z, id=self.call)])
        self.assertTrue(result["locations_verified"] and result["review_required"])
        self.assertTrue(self.verify(reply([self.call], "Incorrect fact."))["review_required"])
        self.assertTrue(self.verify(reply([self.call], "Timeout: 30. Tỉ lệ 2:1."))["review_required"])

    def test_allow_abstention_without_verification(self):
        answer = self.verify(reply([], "Chưa có nội dung.", "insufficient"))
        self.assertFalse(answer["locations_verified"])
        self.assertTrue(answer["review_required"])

    def test_strict_shape_limits_and_invented_references(self):
        candidates = [
            reply([]), reply([self.call], status="insufficient"), reply([self.call, self.call]),
            reply(["E99"]), reply([self.call.lower()]), reply([{"id": self.call}]),
            reply(self.call), reply([False]), reply([[self.call]]), reply([self.call], ""),
            reply(["E01"], "x" * 4097), reply([f"E{n:02}" for n in range(1, 10)]),
            reply([self.call]) + " {}", b"\xff", b"x" * (REPLY_LIMIT + 1),
            '{"status":"answer","status":"answer","answer":"ok","citations":["E01"]}',
            reply([self.call])[:-1] + ',"verified":true}', reply([self.call], "\ud800"),
            reply([self.call], "timeout\u202e 34"), reply([self.call], "\x1b[2J"),
            "```json\n" + reply([self.call]) + "\n```",
        ]
        for value in ("src/foo.py:1", "tests\\foo.py", "file://fake", "foo.py#L5",
                      "Line 29", "dòng 12", "Ｅ９９", "L3-L8", "see [E01]"):
            candidates.append(reply([self.call], value))
        for raw in candidates:
            with self.subTest(kind=str(raw)[:70]), self.assertRaises(AstraError):
                self.verify(raw)

    def test_stale_or_modified_prompt_is_rejected(self):
        raw = reply([self.call])
        modified = project_from_files("fixture", {"src/x.py": "def accept_pear(): pass\n"})
        mutated = dict(self.brief, evidence=[])
        for project, query, arm, digest, flag in [
                (modified, QUERY, "bm25", self.digest, False),
                (self.project, QUERY + "!", "bm25", self.digest, False),
                (self.project, QUERY, "graph", self.digest, False),
                (self.project, QUERY, "bm25", self.digest, True),
                (self.project, QUERY, "bm25", envelope(mutated)["sha256"], False)]:
            with self.assertRaisesRegex(AstraError, "sample_digest"):
                verify_reply(project, query, arm, digest, raw, recover=flag)

    def test_wire_and_receipt(self):
        data = json.loads(display(self.brief, "request"))
        raw = (data["system"] + "\n" + data["prompt"]).encode()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), self.digest)
        self.assertEqual(len(raw), data["prompt_bytes"])
        req = request(self.brief)
        self.assertEqual(request_from(req.wire(True)), req)
        self.assertEqual(req.tools, ())
        self.assertEqual(req.max_tokens, 1024)
        self.assertEqual([m.content for m in req.messages], [data["system"], data["prompt"]])

    def test_reader_and_cli_options(self):
        cli = script("repo_intel.py")
        parse, execute = cli["parser"]().parse_args, cli["execute"]
        cmd = ["brief", "fixture", QUERY, "--arm", "bm25"]
        self.assertEqual(json.loads(execute(parse(cmd)))["schema"], "astra.repo-brief.v1")
        req = json.loads(execute(parse(cmd + ["--builder", "v3", "--format", "request"])))
        self.assertEqual(req, envelope(self.brief))
        check = parse(["verify-citations", "fixture", QUERY, "--arm", "bm25",
                       "--sha256", req["sha256"]])
        with patch.object(sys, "stdin", SimpleNamespace(buffer=io.BytesIO(reply([self.call]).encode()))):
            self.assertTrue(execute(check)["locations_verified"])
        for args in (["--recover"], ["--builder", "v2", "--format", "request"],
                     ["--builder", "v3", "--profile", "compact"]):
            with self.assertRaises(AstraError):
                execute(parse(cmd + args))


class GuardedQuestionTests(unittest.TestCase):
    def setUp(self):
        self.ask = script("repo_ask.py")["execute"]
        self.args = SimpleNamespace(project="fixture", query=QUERY, arm="bm25",
                                    recover=False, live=True)
        self.backend = Mock()
        b = self.backend
        b.screen = dict(candidate=True)
        b.ready = dict(authenticated=True, unkeyed_status=401, context=CONTEXT, model=MODEL)
        b.rows = [dict(key="turn1", wall_s=2, total_s=3, trim=dict(status="ok"),
                       finish="stop", calls=0, prompt=14, generated=5)]
        guard = dict(peak_vram_mib=1000, peak_temp_c=45, min_avail_phys_gib=3,
                     min_commit_margin_gib=2, min_c_free_gib=10)
        b.release = dict(clean=True, turns=1, guard=guard, cross_checked=True)
        b.stream.return_value = Completion(Message("assistant", reply(["E01"])), "stop",
                                           Usage(14, 5))
        mocks = dict(LiveBackend=Mock(return_value=b), lease_only=nullcontext,
                     snapshot=Mock(return_value=SimpleNamespace(available_gib=6)))
        self.override = patch.dict(self.ask.__globals__, mocks)
        self.override.start()
        self.addCleanup(self.override.stop)

    def test_preview_cannot_launch(self):
        self.args.live = False
        self.assertFalse(self.ask(self.args)["engine_started"])
        self.backend.preflight.assert_not_called()

    def test_defer_on_resource_conflicts(self):
        for busy, ram in ((True, 7), (False, 5.84), (False, None)):
            self.backend.screen = dict(candidate=not busy)
            self.ask.__globals__["snapshot"].return_value.available_gib = ram
            with self.assertRaisesRegex(AstraError, "host_busy"):
                self.ask(self.args)
        self.backend.start.assert_not_called()
        self.assertEqual(self.backend.cancel.call_count, 3)

    def test_just_one_guarded_turn_then_verify(self):
        result = self.ask(self.args)
        self.assertTrue(result["run"]["released"] and result["review_required"])
        self.backend.stream.assert_called_once()
        self.backend.shutdown.assert_called_once()
        self.backend.cancel.assert_called_once()

    def test_fail_closed_on_partial_release(self):
        self.backend.release["clean"] = False
        with self.assertRaisesRegex(AstraError, "release_unverified"):
            self.ask(self.args)
        self.backend.cancel.assert_called_once()

    def test_cancel_on_stream_failure_without_publishing_text(self):
        self.backend.stream.side_effect = AstraError("interrupted")
        with self.assertRaisesRegex(AstraError, "interrupted"):
            self.ask(self.args)
        self.backend.cancel.assert_called_once()
