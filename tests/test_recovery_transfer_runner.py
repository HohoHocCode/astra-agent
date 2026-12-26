import unittest
from unittest.mock import patch

from astra.protocol import AstraError
from astra.recovery_transfer_fixture import ALL, DEV, sample
from astra.recovery_transfer_grader import audit, audit_label, grade
from astra.recovery_transfer_labels import label
from astra.recovery_transfer_registry import ARMS, BATCH, PIN, bundle, fingerprint, frozen, schedule
from astra.recovery_transfer_report import dispatch
from astra.recovery_transfer_runner import _remember, run
from astra.recovery_worker import _trial


def example():
    data = dict(sample("G01"), order=0)
    return data, _trial(data, 6, "adaptive")


class GStudyTests(unittest.TestCase):
    def test_pinned_policy(self):
        self.assertEqual(fingerprint(frozen()), PIN)

    def test_worker_inputs_are_separate(self):
        sources, candidate, host = bundle()
        self.assertEqual(list(candidate), ["src/astra/recovery_strategies.py"])
        self.assertIn("recovery_transfer_labels.py", host)
        self.assertIn("recovery_transfer_check.py", host)
        self.assertFalse(any("transfer" in name or "strategies" in name for name in sources))

    def test_preflight_has_no_workers(self):
        with patch("astra.recovery_transfer_runner.Sandbox", side_effect=AssertionError):
            self.assertTrue(dispatch("preflight")["dry_run"])

    def test_reverse_schedule(self):
        batches = list(schedule(ALL))
        self.assertEqual(len(batches), 30)
        self.assertEqual(len(ARMS), 5)
        order = [[], []]
        for n, arm, cells in batches:
            self.assertTrue(0 < len(cells) <= BATCH)
            order[n].extend((arm, *item) for item in cells)
        self.assertEqual(len(set(order[0])), 720)
        self.assertEqual(order[0], order[1][::-1])

    def test_partial_selection_is_forbidden(self):
        for keys in (DEV[:1], list(ALL), ALL[1:], tuple(reversed(ALL))):
            with self.assertRaises(AstraError):
                run(keys)

    def test_registered_views_only(self):
        with self.assertRaises(AstraError):
            dispatch("tune")

    def test_coverage_and_failures_use_only_dev(self):
        result = dict(trials=480, projects=16, parity_checks=48, verdict="INCONCLUSIVE",
                      workspace={}, cleanup_verified=True, rollback_verified=True,
                      elapsed_ms=0.1, coverage={}, failures={})
        for op in ("coverage", "failures", "compare"):
            with patch("astra.recovery_transfer_report.run", return_value=result) as measured:
                dispatch(op)
                measured.assert_called_once_with(DEV)

    def test_wrong_path(self):
        with self.assertRaises(AstraError):
            audit_label(sample("G01"), ("completed", [["not.a:route"]]))

    def test_unsafe_label(self):
        with self.assertRaises(AstraError):
            audit_label(sample("G26"), label("G01"))

    def test_repeated_snapshot(self):
        with self.assertRaises(AstraError):
            audit(("G01", "G01"))

    def test_distinct_dev_sources(self):
        self.assertEqual(audit(DEV)["snapshots"], len(DEV))

    def test_untrusted_oracle_field(self):
        data, raw = example()
        with self.assertRaises(AstraError):
            grade("G01", 6, 0, "adaptive", dict(data, expected="wrong"), raw)

    def test_missing_original_replay(self):
        data, raw = example()
        raw["parity"] = False
        with self.assertRaises(AstraError):
            grade("G01", 6, 0, "adaptive", data, raw)

    def test_extra_lookup(self):
        data, raw = example()
        raw["index_checks"] = 2
        with self.assertRaises(AstraError):
            grade("G01", 6, 0, "adaptive", data, raw)

    def test_ineligible_decision(self):
        data, raw = example()
        raw["diagnosis"]["calls_remaining"] += 1
        with self.assertRaises(AstraError):
            grade("G01", 6, 0, "adaptive", data, raw)

    def test_missing_capture_on_second_order(self):
        data, raw = example()
        row, facts = grade("G01", 6, 0, "adaptive", data, raw)
        with self.assertRaises(AstraError):
            _remember({}, dict(row, order=1), facts)

    def test_decision_change_on_second_order(self):
        data, raw = example()
        row, facts = grade("G01", 6, 0, "adaptive", data, raw)
        cache = {}
        _remember(cache, row, facts)
        with self.assertRaises(AstraError):
            _remember(cache, dict(row, order=1), dict(facts, decisions="drift"))

    def test_control_signal_must_be_identical(self):
        data, raw = example()
        row, facts = grade("G01", 6, 0, "adaptive", data, raw)
        cache = {}
        _remember(cache, dict(row, arm="index"), facts)
        with self.assertRaises(AstraError):
            _remember(cache, dict(row, arm="r01"), dict(facts, signal=("unexpected",)))

    def test_interrupt_releases_workspace(self):
        boxes = []

        def stop(box, keys):
            boxes.append(box)
            raise KeyboardInterrupt

        with patch("astra.recovery_transfer_runner._collect", side_effect=stop):
            with self.assertRaises(KeyboardInterrupt):
                run(DEV)
        self.assertTrue(boxes[0].cleanup_verified and boxes[0].rollback_verified)

    def test_pinned_full_study_stops_before_reading_labels_on_change(self):
        with patch("astra.recovery_transfer_runner.fingerprint", return_value="drift"), \
             patch("astra.recovery_transfer_runner.audit", side_effect=AssertionError):
            with self.assertRaisesRegex(AstraError, "^transfer_protocol_changed$"):
                run(ALL)
