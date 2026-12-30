"""Model-free controller tests. No local engine, private cache or live ledgers."""
import copy
import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

from astra import self_grade as grade, self_study as study
from astra.protocol import AstraError, Completion, Message, Usage
from astra.self_tasks import TASKS, snapshots


def reports(mapping):
    return {k: dict(bits=bits, reason="correct" if "0" not in bits else "mismatch")
            for k, bits in mapping.items()}


class UnitChecks(unittest.TestCase):
    def test_pinned_inputs_and_starters(self):
        data = snapshots()
        self.assertEqual(list(data), [f"T{i:02}" for i in range(1, 7)])
        self.assertEqual([k for k, (a, b) in data.items() if a == b], ["T03"])
        for k, spec in TASKS.items():
            self.assertEqual((len(spec.visible), len(spec.hidden)), (2, 4))
            self.assertEqual(len(grade.START[k]), 6)
            self.assertTrue(set(grade.START[k]) <= set("01"))
            req = study.initial(k, data[k][1])
            self.assertEqual(req.tools, ())
            self.assertFalse(req.think)
            self.assertIn(data[k][1], req.messages[-1].content)
            self.assertIn(grade.canonical(spec.visible), req.messages[-1].content)
            self.assertNotIn(grade.canonical(spec.hidden), req.messages[-1].content)
            self.assertNotIn(spec.digest, req.messages[-1].content)
            self.assertLessEqual(req.max_tokens, 1024)

    def test_changed_source_fails_before_guest(self):
        with patch.object(Path, "read_text", return_value="def byte_count(value): return 0\n"):
            with self.assertRaisesRegex(AstraError, "snapshot_changed"):
                TASKS["T01"].source()

    def test_first_pass_sends_only_visible_inputs(self):
        with patch.object(grade, "run_guest") as worker:
            worker.return_value = dict(results=[dict(key="T01", outcomes=[False, True],
                                                    reason="mismatch")])
            out = grade.evaluate({"T01": "not executable text"})
            row, = worker.call_args.args[0]
        self.assertEqual(out["T01"]["bits"], "01")
        self.assertEqual(row["inputs"], [["a"], ["é"]])
        self.assertEqual(row["expected"], ["3", "4"])
        self.assertIn("not executable text", row["candidate"])
        self.assertNotIn("Hà Nội", row["candidate"])

    def test_reject_bad_grades_and_incomplete_output(self):
        with patch.object(grade, "run_guest") as worker:
            self.assertEqual(grade.evaluate({"T01": ""})["T01"]["bits"], "00")
            self.assertEqual(grade.evaluate({"T01": ""}, hidden=True)["T01"]["bits"], "000000")
            with self.assertRaisesRegex(AstraError, "proposal_size"):
                grade.evaluate({"T01": "é" * 8193})
            with self.assertRaisesRegex(AstraError, "function_scope"):
                grade.evaluate({"T07": "KEEP"})
            worker.assert_not_called()
            for key, outcomes in (("T02", [True, True]), ("T01", [True]), ("T01", [True, 1]),
                                  ("T01", [False, True])):
                worker.return_value = dict(results=[dict(key=key, outcomes=outcomes, reason="correct")])
                with self.assertRaises(AstraError):
                    grade.evaluate({"T01": "KEEP"})

    def test_guest_checks_never_override_missed_control(self):
        codes = {k: "corrected" for k in TASKS}
        checked = reports(dict.fromkeys(TASKS, "111111"))
        self.assertFalse(grade.summarize(codes, checked)["eligible"])
        codes["T03"] = grade.KEEP
        self.assertTrue(grade.summarize(codes, checked)["eligible"])
        checked["T06"] = dict(bits="111011", reason="mismatch")
        report = grade.summarize(codes, checked)
        self.assertEqual((report["solved"], report["lost"], report["eligible"]), (5, 1, False))
        checked = reports(grade.START)
        self.assertFalse(grade.summarize(codes, checked)["eligible"])
        for key in ("T01", "T02", "T04"):
            checked[key] = dict(bits="111111", reason="correct")
        self.assertTrue(grade.summarize(codes, checked)["eligible"])

    def test_controls_reject_changed_reference_or_starter(self):
        good = reports(dict.fromkeys(TASKS, "111111"))
        bad = reports(grade.START)
        with patch.object(grade, "evaluate", side_effect=[bad, bad, good, good, good, bad]):
            for why in ("reference_changed", "initial_changed"):
                with self.assertRaisesRegex(AstraError, why):
                    grade.controls()
            self.assertEqual(grade.controls()["reference_checks"], 36)

    def test_negative_controls_require_the_expected_cause_of_failure(self):
        ok = reports(dict(T01="110000", T02="000000", T03="000000"))
        for key in ("T02", "T03"):
            ok[key]["reason"] = "ValueError"
        with patch.object(grade, "evaluate", return_value=ok):
            self.assertEqual(grade.negative_controls(), 3)
            ok["T02"]["reason"] = "mismatch"
            with self.assertRaisesRegex(AstraError, "scope_control"):
                grade.negative_controls()
            ok["T01"]["bits"] = "111111"
            with self.assertRaisesRegex(AstraError, "split_control"):
                grade.negative_controls()


class Controller(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch.object(study, "CACHE", self.root))
        self.enterContext(patch.object(study, "version", return_value="unit"))
        self.enterContext(patch.object(study, "controls", return_value=dict(
            study="unit", tasks=6, reference_checks=36, starter_checks=20, starter_solved=1)))
        self.enterContext(patch.object(study, "negative_controls", return_value=3))
        self.enterContext(patch.object(study, "read_run", side_effect=self.read))
        self.guest = self.enterContext(patch.object(study, "evaluate"))
        self.records = {}
        self.files = ["improve-1000000000000000.jsonl"]
        self.retry = ["improve-2000000000000000.jsonl"]
        self.visible = reports({k: b[:2] for k, b in grade.START.items()})
        self.wrong = [k for k, x in self.visible.items() if "0" in x["bits"]]

    def read(self, name):
        return {}, self.records[name], {}

    def write(self, files, previous, selected, answer):
        items = study.prompts(previous, selected)
        batch = []

        class LocalStub:
            def stream(self, req, callback):
                return Completion(Message("assistant", answer), "stop", Usage(50, 4))

        def record(key, info):
            batch.append(dict(case=key, result=info, rows=[
                dict(prompt=50, generated=4, cached=0, total_s=1.0)]))

        study.generate(LocalStub(), items, previous, record)
        self.records[files[0]] = batch

    def initial(self):
        study.verify_controls()
        self.write(self.files, [], None, "KEEP")
        self.guest.return_value = self.visible
        info = study.prepare(self.files)
        self.assertEqual(info["revision_keys"], self.wrong)
        self.guest.assert_called_once_with(dict.fromkeys(TASKS, "KEEP"))

    def test_no_controls_no_live_start(self):
        with self.assertRaisesRegex(AstraError, "missing_study_record"):
            study.prompts([], None)
        with patch.object(sys, "path", sys.path.copy()):
            root = Path(__file__).resolve().parents[1]
            cli = runpy.run_path(str(root / "scripts/live.py"))
        args = cli["parser"]().parse_args(["improve", "--case", "T01"])
        with patch.dict(cli["execute"].__globals__, LiveBackend=lambda: self.fail("engine reached")):
            with self.assertRaisesRegex(AstraError, "missing_study_record"):
                cli["execute"](args)

    def test_cached_feedback_cannot_be_replaced(self):
        self.initial()
        self.guest.return_value = reports(dict.fromkeys(TASKS, "11"))
        with self.assertRaisesRegex(AstraError, "study_changed"):
            study.prepare(self.files)
        with self.assertRaisesRegex(AstraError, "study_key"):
            study.saved("../outside")
        self.assertEqual([p.key for p in study.prompts(self.files, None)], self.wrong)

    def test_proof_binds_starter_and_negative_controls(self):
        key = study.fingerprint(["controls", "unit"])
        study.saved(key, dict(study="unit", tasks=6, reference_checks=36,
                              starter_checks=20, starter_solved=1, negative_controls=2))
        with self.assertRaisesRegex(AstraError, "study_controls"):
            study.start()

    def test_retry_scope_and_examples(self):
        self.initial()
        for selected in (["T03"], ["T01", "T01"], ["T02", "T01"], ["missing"], []):
            with self.assertRaisesRegex(AstraError, "function_scope"):
                study.prompts(self.files, selected)
        item, = study.prompts(self.files, ["T01"])
        self.assertEqual(item.request.messages[-2].content, "KEEP")
        self.assertIn("number(s) 2.", item.request.messages[-1].content)
        self.assertNotIn("Hà Nội", str(item.request.wire(True)))
        self.assertFalse(item.request.tools)

    def test_origin_and_sequence_before_hidden_grade(self):
        self.initial()
        self.write(self.retry, self.files, None, "pass")
        baseline = self.records[self.retry[0]]
        for edit in (dict(originals=[]), dict(study="prior"), dict(request="other"),
                     dict(reason="accepted"), dict(ok=False)):
            altered = copy.deepcopy(baseline)
            altered[0]["result"].update(edit)
            self.records[self.retry[0]] = altered
            with self.assertRaisesRegex(AstraError, "function_record"):
                study.score(self.files, self.retry)
        self.records[self.retry[0]] = baseline[:-1]
        with self.assertRaisesRegex(AstraError, "function_coverage"):
            study.score(self.files, self.retry)
        early = "improve-0999999999999999.jsonl"
        self.records[early] = baseline
        with self.assertRaisesRegex(AstraError, "function_sequence"):
            study.score(self.files, [early])
        with self.assertRaisesRegex(AstraError, "function_coverage"):
            study.score(self.files, [])
        self.assertEqual(self.guest.call_count, 1)

    def test_round_trip_preserves_the_clean_function_and_never_applies_code(self):
        baseline = snapshots()
        self.initial()
        self.write(self.retry, self.files, None, "def example(): pass")
        self.guest.side_effect = [reports(grade.START), reports(dict.fromkeys(self.wrong, "111111"))]
        out = study.score(self.files, self.retry)
        self.assertEqual((out["initial"]["solved"], out["final"]["solved"]), (1, 6))
        self.assertEqual(out["cost"]["retry"]["requests"], 5)
        self.assertTrue(out["eligible"])
        self.assertFalse(out["applied"])
        self.assertEqual(out["recovered"], self.wrong)
        self.assertEqual(out["lost"], [])
        self.assertEqual(baseline, snapshots())
        saved = json.loads((self.root / out["local_report"]).read_bytes())
        self.assertIn("+def example", saved["diffs"]["T01"])
        self.assertEqual(saved["diffs"]["T03"], "")
        self.assertNotIn("def example", json.dumps(out))

    def test_no_second_attempt_if_all_visible_checks_pass(self):
        study.verify_controls()
        self.write(self.files, [], None, "KEEP")
        self.guest.side_effect = [reports(dict.fromkeys(TASKS, "11")),
                                  reports(dict.fromkeys(TASKS, "111111"))]
        self.assertFalse(study.prepare(self.files)["revision_keys"])
        out = study.score(self.files, [])
        self.assertFalse(out["eligible"])
        self.assertEqual(out["cost"]["retry"]["requests"], 0)

    def test_loss_on_partial_first_answer_stops_expansion(self):
        self.initial()
        self.write(self.retry, self.files, None, "def example(): pass")
        # T01 learned a new hidden case on its first response. It loses that case
        # on retry but retains every passing test in the original faulty file.
        first = reports(dict(grade.START, T01="101010"))
        final = reports(dict(dict.fromkeys(self.wrong, "111111"), T01="110111"))
        self.guest.side_effect = [first, final]
        out = study.score(self.files, self.retry)
        self.assertEqual(out["final"]["lost"], 0)
        self.assertEqual(out["final"]["solved"], 5)
        self.assertEqual(out["retry_losses"], 1)
        self.assertEqual(out["revision_changes"]["T01"]["hidden"]["lost"], 1)
        self.assertFalse(out["eligible"])
        self.assertFalse(out["final"]["eligible"])

    def test_visible_results_cannot_change_after_preparation(self):
        self.initial()
        self.write(self.retry, self.files, None, "pass")
        self.guest.return_value = reports(dict.fromkeys(TASKS, "111111"))
        with self.assertRaisesRegex(AstraError, "visible_changed"):
            study.score(self.files, self.retry)
