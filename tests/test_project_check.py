"""Synthetic round trip for the additional projects. No model, network or cached benchmark."""
from __future__ import annotations

import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from astra import feedback, ledgers, polyglot, project_check as check
from astra.protocol import CONTEXT, MODEL, AstraError, Completion, Message, Usage, encode

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
SUITE = """class Sample:
    def test_z(self): pass
    def test_a(self): pass
    def test_b(self): pass
"""


def grade(key, *failures):
    return dict(key=key, ok=not failures, failed=list(failures),
                counts=[3, len(failures), 0, 0, 0, 0])


def record(key, wave=None, **updates):
    result = dict(ok=True, reason="ungraded", mode="greedy", prediction="old_" + key,
                  dataset="projects")
    if wave:
        result.update(mode=wave, exposure=check.assignment(key, wave)[1],
                      originals=["public-1000000000000000.jsonl"], prediction=wave + key)
    result.update(updates)
    return dict(case=key, result=result, rows=[dict(prompt=30, generated=20, cached=4,
                total_s=2, wall_s=1, trim=dict(status="ok"))])


class ProjectStudy(unittest.TestCase):
    def test_fixed_assignment(self):
        self.assertEqual(len(polyglot.PROJECTS), 10)
        self.assertEqual(sum(polyglot.PROJECTS.values()), 197)
        self.assertTrue(polyglot.PROJECTS.keys().isdisjoint(polyglot.CASES))
        self.assertNotEqual(polyglot.PROJECT_SHA, polyglot.SHA)
        modes = ["tests_a", "fresh_b", "fresh_a", "tests_b"] * 2 + ["tests_a", "fresh_b"]
        for k, expected in zip(polyglot.PROJECTS, modes, strict=True):
            a, b = (check.assignment(k, w) for w in check.WAVES)
            self.assertNotEqual(a[0], b[0])
            self.assertEqual(a[1], expected)
            self.assertEqual(a[1][-1], b[1][-1])
        with self.assertRaisesRegex(AstraError, "project_assignment"):
            check.assignment("list-ops", "wave1")


class ProjectRoundTrip(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch.object(ledgers, "RUNS", self.root))
        self.enterContext(patch.object(feedback, "CACHE", self.root))
        self.enterContext(patch.object(polyglot, "PROJECTS", dict(x=3, y=3, z=3)))
        data = {k: {k + ".py": "pass", k + "_test.py": SUITE, ".meta/example.py": "secret",
                    polyglot.PRIMARY: "task " + k} for k in polyglot.PROJECTS}
        self.enterContext(patch.object(polyglot, "load", return_value=data))
        self.guest = self.enterContext(patch.object(polyglot, "run_guest"))
        self.initial = [grade("x"), grade("y", "test_a"), grade("z", "test_b")]
        self.guest.return_value = dict(results=self.initial)
        self.base = self.write("public", 1, [record(k) for k in "xyz"])
        self.first = self.write("revise", 2, [record(k, "wave1") for k in "yz"])
        self.second = self.write("revise", 3, [record(k, "wave2") for k in "yz"])
        feedback.notes(self.base, create=True, confirm=True)
        self.guest.reset_mock()

    def write(self, op, ix, rows, *, clean=True):
        name = f"{op}-{ix * 10**15}.jsonl"
        guard = dict(peak_vram_mib=5000, peak_temp_c=65, min_avail_phys_gib=2.5,
                     min_commit_margin_gib=12, min_c_free_gib=20)
        for pos, row in enumerate(rows, 1):
            row["rows"][0]["key"] = "turn" + str(pos)
        data = [dict(operation=op, screen=dict(candidate=True)),
                dict(startup=dict(authenticated=True, unkeyed_status=401, model=MODEL,
                                  context=CONTEXT)), *rows,
                dict(release=dict(clean=clean, turns=len(rows), cross_checked=True, guard=guard))]
        (self.root / name).write_bytes(b"".join(encode(item) + b"\n" for item in data))
        return [name]

    def test_exposure_unchanged_by_earlier_success(self):
        a, b = (check.examples(self.base, wave, ["y"])[0].request for wave in check.WAVES)
        self.assertEqual(a.messages[:-2], b.messages[:-2])
        self.assertEqual(a.messages[-1], b.messages[-1])
        self.assertEqual(a.max_tokens, b.max_tokens)
        self.assertIn("omitted", a.messages[-2].content)
        self.assertEqual(b.messages[-2].content, "old_y")
        for r in (a, b):
            self.assertIn("test_b", r.messages[-1].content)
            for value in ("test_a", "test_z", "secret", "Failures:"):
                self.assertNotIn(value, str(r.wire(True)))
            self.assertEqual(r.tools, ())
        for bad in (["x"], ["z", "y"], ["y", "y"], [], ["q"]):
            with self.assertRaisesRegex(AstraError, "revision_scope"):
                check.examples(self.base, "wave1", bad)

    def test_live_cli_keeps_binding(self):
        with patch.object(sys, "path", sys.path.copy()):
            cli = runpy.run_path(str(SCRIPTS / "live.py"))
        args = cli["parser"]().parse_args(["revise", "wave1", *self.base, "--case", "y"])
        args.items = check.examples(args.files, args.mode, args.case)
        calls = []

        class MockModel:
            def stream(self, req, callback):
                return Completion(Message("assistant", "pass"), "stop", Usage(30, 1))

        cli["run_batch"](MockModel(), args, lambda key, doc: calls.append((key, doc)))
        self.assertEqual(calls, [("y", dict(ok=True, reason="ungraded", mode="wave1",
                          originals=self.base, exposure="fresh_b", prediction="pass"))])

    def test_first_attempt_coverage_and_release(self):
        for rows in ([record("x")], [record(k) for k in "xzy"], [record(k) for k in "xyy"],
                     [record("x", dataset="exercises")], [record("x", ok=False)]):
            with self.assertRaises(AstraError):
                feedback.base(self.write("public", 5, rows), confirm=True)
        incomplete = self.write("revise", 6, [record("y", "wave1")], clean=False)
        with self.assertRaisesRegex(AstraError, "release_unverified"):
            check.compare(incomplete, self.second)
        self.guest.assert_not_called()

    def test_reject_inconsistent_notes(self):
        changed = [grade("x"), grade("y", "test_z"), grade("z", "test_a")]
        self.guest.return_value = dict(results=changed)
        with self.assertRaisesRegex(AstraError, "feedback_changed"):
            feedback.notes(self.base, create=True, confirm=True)
        for item in (grade("x", "test_z", "test_z"), grade("x", "test_other"), {},
                     dict(grade("x", "test_b"), counts=[0, 1, 0, 0, 0, 0])):
            with self.assertRaises(AstraError):
                feedback.validate([item, *changed[1:]], feedback.source_tests(confirm=True),
                                  confirm=True)

    def test_reject_bad_pairs_before_grading(self):
        good = record("y", "wave1")
        bad_cost = record("y", "wave1")
        bad_cost["rows"][0]["cached"] = 31
        for rows in ([good], [good, good], [record("x", "wave1"), good],
                     [good, record("z", "wave1", originals=["different"])],
                     [good, record("z", "wave1", exposure="tests_a")],
                     [bad_cost, record("z", "wave1")]):
            with self.assertRaises(AstraError):
                check.compare(self.write("revise", 2, rows), self.second)
        late = self.write("revise", 4, [record(k, "wave1") for k in "yz"])
        with self.assertRaisesRegex(AstraError, "project_sequence"):
            check.compare(late, self.second)
        with self.assertRaisesRegex(AstraError, "project_record"):
            check.compare(self.second, late)
        self.guest.assert_not_called()

    def test_pair_reports_cost_and_preserves_original_success(self):
        self.guest.side_effect = [dict(results=self.initial), dict(results=[
            grade("x"), grade("y"), grade("z", "test_b")])]
        result = check.compare(self.first, self.second)
        self.assertEqual(result["initial_solved"], 1)
        self.assertEqual(result["solved"], dict(prior=1, redraft=2))
        self.assertTrue(result["confirmed"])
        self.assertEqual(result["unshown_net"], 1)
        self.assertEqual(result["cost"]["initial"]["requests"], 3)
        self.assertEqual(result["cost"]["prior"]["prompt"], 60)
        for i, wave in enumerate(("wave2", "wave1")):
            rows = self.guest.call_args_list[i].args[0]
            self.assertEqual([s["candidate"] for s in rows], ["old_x", wave + "y", wave + "z"])

    def test_passing_module_cannot_change(self):
        self.guest.return_value = dict(results=[grade("x", "test_a"), *self.initial[1:]])
        with self.assertRaisesRegex(AstraError, "original_grade_changed"):
            check.compare(self.first, self.second)

    def test_no_confirmation_from_visible_only_gain_or_unknown_or_loss(self):
        tests = feedback.source_tests(confirm=True)
        for before, after in (([grade("y", "test_b"), grade("z")], [grade("y"), grade("z")]),
                              ([grade("y", "test_a"), grade("z")], [grade("y"), grade("z", "test_a")]),
                              (self.initial[1:], [grade("y"), dict(key="z", counts=None,
                                                                  failed=[], ok=False)])):
            reports = {p: feedback.validate([grade("x"), *rows], tests, confirm=True)
                       for p, rows in zip(check.POLICIES, (before, after), strict=True)}
            result = check.differences({"y", "z"}, reports, tests)
            self.assertFalse(result["confirmed"])
        self.assertIsNone(result["unshown_net"])
