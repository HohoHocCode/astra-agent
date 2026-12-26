import json
import unittest
from unittest.mock import patch

from astra import recovery_evaluation as study
from astra.protocol import AstraError
from astra.recovery_fixture import DEV, sample
from astra.recovery_report import dispatch, markdown
from astra.recovery_worker import _batch, _trial
from astra.sandbox_transport import recovery_batch


def trial(arm="adaptive"):
    data = dict(sample("Z01"), order=0)
    return data, _trial(data, 12, arm)


class RecoveryBoundary(unittest.TestCase):
    def test_overview_is_dry(self):
        with patch.object(study, "Sandbox", side_effect=AssertionError):
            view = dispatch("overview")
            self.assertEqual(view["planned_trials"], 960)
            self.assertEqual(view["development"], list(DEV))
            self.assertFalse(view["planner_changed"])

    def test_preflight_does_not_create_workspace(self):
        with patch.object(study, "Sandbox", side_effect=AssertionError):
            self.assertEqual(dispatch("preflight")["candidate_files"], 1)

    def test_oracles_are_host_only(self):
        sources, additions, grade = study.bundle()
        self.assertIn("recovery_labels.py", grade)
        self.assertEqual(list(additions), ["src/astra/recovery_strategies.py"])
        for name in sources:
            self.assertFalse(any(word in name for word in ("recovery_labels", "recovery_check",
                                                          "recovery_fixture", "recovery_decision",
                                                          "recovery_strategies")))

    def test_no_partial_runs(self):
        with patch.object(study, "_isolated", side_effect=AssertionError):
            for keys in (DEV[:1], list(DEV), tuple(reversed(DEV))):
                with self.assertRaises(AstraError):
                    study.run(keys)

    def test_no_check_diagnosis(self):
        with patch.object(study, "_isolated", side_effect=AssertionError):
            for op in ("diagnose", "frontier", "simulate"):
                with self.assertRaises(AstraError):
                    dispatch(op, "Z03")

    def test_no_unknown_operation(self):
        with self.assertRaises(AstraError):
            dispatch("train")

    def test_worker_rejects_metadata(self):
        data = dict(sample("Z01"), order=0)
        for key in ("key", "label", "expected", "history", "route", "answer"):
            with self.assertRaises(AstraError):
                _trial(dict(data, **{key: []}), 6, "adaptive")

    def test_unknown_cap_and_order(self):
        for order, cap in ((False, 4), (2, 4), (0, 6.0), (0, 8)):
            with self.assertRaises(AstraError):
                _trial(dict(sample("Z01"), order=order), cap, "r01")

    def test_worker_cannot_mix_source_and_arm(self):
        with self.assertRaises(AstraError):
            _batch({"jobs": [[{}, 12, "adaptive"]], "policy": "index"})

    def test_reject_mixed_and_oversize_before_launch(self):
        with patch("astra.sandbox_transport._exchange", side_effect=AssertionError):
            job = ({}, 6, "adaptive")
            for jobs in ([], [job]*97, [None], [job, ({}, 6, "r01")]):
                with self.assertRaises(AstraError):
                    recovery_batch(None, jobs, "adaptive")

    def test_missing_parity(self):
        data, raw = trial()
        raw["parity"] = False
        with self.assertRaises(AstraError):
            study._grade("Z01", 12, 0, "adaptive", data, raw)

    def test_missing_signal_cost(self):
        data, raw = trial("r01")
        raw["index_checks"] = 0
        with self.assertRaises(AstraError):
            study._grade("Z01", 12, 0, "r01", data, raw)

    def test_changed_decision_requires_edge_signal(self):
        data, raw = trial("r01")
        raw["decisions"][0]["edges"] = [True, True]
        with self.assertRaises(AstraError):
            study._grade("Z01", 12, 0, "r01", data, raw)

    def test_missing_replacement(self):
        data, raw = trial()
        raw["decisions"][0]["revised"] = False
        with self.assertRaises(AstraError):
            study._grade("Z01", 12, 0, "adaptive", data, raw)

    def test_detect_false_cause(self):
        data, raw = trial()
        raw["diagnosis"]["failure_reason"] = "UNSAFE_TASK"
        with self.assertRaises(AstraError):
            study._grade("Z01", 12, 0, "adaptive", data, raw)

    def test_fresh_diagnosis(self):
        out = dispatch("diagnose", "Z01", 12)
        self.assertTrue(out["parity"] and out["cleanup_verified"] and out["rollback_verified"])
        self.assertEqual(out["diagnosis"]["failure_reason"], "ATTEMPT_LIMIT")
        self.assertEqual(out["diagnosis"]["calls_remaining"], 7)
        self.assertNotIn("label", json.dumps(out))

    def test_frontier_and_simulation_correspond(self):
        a, b = [dispatch(op, "Z01", 6) for op in ("frontier", "simulate")]
        self.assertEqual(a["decisions"][0]["points"], b["simulations"][0]["alternatives"])
        self.assertTrue(b["lower_bounds_only"] and a["rollback_verified"])

    def test_cleanup_after_interruption(self):
        boxes = []

        def interrupt(box):
            boxes.append(box)
            raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            study._isolated(interrupt)
        self.assertTrue(boxes[0].cleanup_verified and boxes[0].rollback_verified)

    def test_comparison_scope(self):
        with patch("astra.recovery_report.run", return_value={}) as run:
            dispatch("compare")
            run.assert_called_once_with(DEV)

    def test_markdown_preserves_regression(self):
        counts = {"pairs": 3, "gains": 1, "lost_correct": 2,
                  "methods": {a: {"correct": 1} for a in study.ARMS}}
        view = markdown(dict(trials=30, parity_checks=3, cleanup_verified=True,
                             check_gains_12=0, gain_families=[], verdict="REGRESSION",
                             splits={"dev": {"by_cap": {"6": counts}}}))
        self.assertIn("**REGRESSION**", view)
        self.assertIn("| dev | 6 |", view)
        self.assertNotIn("| check |", view)
