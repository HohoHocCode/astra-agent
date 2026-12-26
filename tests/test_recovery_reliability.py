from collections import Counter
from copy import deepcopy
import unittest
from unittest.mock import patch

from astra import recovery_reliability as drills
from astra.protocol import AstraError


class RecoveryReliabilityTests(unittest.TestCase):
    def test_inventory_and_verified_totals(self):
        report = drills.reliability()
        cases = report["cases"]
        self.assertEqual(report["drills"], 20)
        self.assertEqual(report["passed"], 20)
        self.assertEqual(len({c["name"] for c in cases}), 20)
        self.assertEqual(Counter(c["group"] for c in cases),
                         dict(limits=4, loops=3, evidence=4, simulation=3, pairing=3, workspace=3))
        self.assertTrue(all(c["passed"] for c in cases))
        for field in ("verified", "rollback_verified", "cleanup_verified"):
            self.assertIs(report[field], True)

    def test_limit_reasons_remain_distinct(self):
        cases = []
        drills._limits(cases)
        self.assertEqual({c["observed"] for c in cases},
                         {"CALL_LIMIT", "ATTEMPT_LIMIT", "REVISION_LIMIT", "STEP_LIMIT"})

    def test_recursive_calls_and_replayed_dispatch_have_different_outcomes(self):
        cases = []
        drills._loops(cases)
        self.assertEqual({c["name"]: c["observed"] for c in cases}, {
            "self_call": "insufficient_evidence", "mutual_calls": "insufficient_evidence",
            "replayed_read": "no_progress"})

    def test_rejected_evidence_never_changes_original_report(self):
        raw = drills._trial(drills._data(), 6, "adaptive")
        original = deepcopy(raw)
        expected = ("completed", [["drill.mail:submit", "drill.mail:send", "drill.mail:deliver"]])
        cases = []
        drills._evidence(cases, raw, expected)
        self.assertEqual(raw, original)
        self.assertTrue(drills._grade(raw, expected)["correct"])
        self.assertEqual({c["observed"] for c in cases}, {
            "invalid_citation", "unread_evidence", "missing_live_read", "invalid_trial_proof"})

    def test_each_simulation_fault_is_scoped(self):
        inspect = drills.recovery_controller.inspect
        cases = []
        drills._simulation(cases)
        self.assertIs(drills.recovery_controller.inspect, inspect)
        self.assertEqual([c["observed"] for c in cases], ["simulation_mismatch"]*3)
        trial = drills._trial(drills._data(), 6, "adaptive")
        self.assertTrue(trial["parity"])
        self.assertTrue(trial["report"]["verified"])

    def test_pair_identity_and_grading_are_separate(self):
        jobs = [(drills._data(), 6, "adaptive")]
        packet = drills._batch(dict(jobs=jobs, policy=None))
        (raw, _), = drills._match(packet, jobs)
        cases = []
        drills._pairs(cases, packet, raw)
        self.assertEqual({c["name"]: c["observed"] for c in cases}, {
            "different_cap": "trial_identity_mismatch", "different_order": "trial_identity_mismatch",
            "wrong_path_label": "incorrect"})

    def test_all_interruption_phases_release_inventory(self):
        for phase in ("active", "rolling_back", "cleaning"):
            with self.subTest(phase=phase):
                self.assertEqual(drills._workspace(phase),
                                 dict(status="clean", remaining_files=0, remaining_directories=0,
                                      rollback_verified=True, cleanup_verified=True))

    def test_untriggered_interrupt_fails(self):
        with self.assertRaisesRegex(AstraError, "^recovery_cleanup_failed$"):
            drills._workspace("no_interrupt")

    def test_accepted_fault_cannot_count_as_passed(self):
        cases = []
        with self.assertRaisesRegex(AstraError, "^recovery_fault_accepted$"):
            drills._reject(cases, "evidence", "example", "invalid_citation", lambda: False)
        self.assertEqual(cases, [])

    def test_unrelated_error_cannot_count_as_passed(self):
        def unrelated():
            raise AstraError("time_limit")

        cases = []
        with self.assertRaisesRegex(AstraError, "^unexpected_recovery_error$"):
            drills._reject(cases, "evidence", "example", "invalid_citation", unrelated)
        self.assertEqual(cases, [])

    def test_missing_drill_group_invalidates_report(self):
        with patch.object(drills, "_simulation", return_value=None):
            with self.assertRaisesRegex(AstraError, "^incomplete_recovery_drills$"):
                drills.reliability()

    def test_workspace_flags_are_both_required(self):
        for missing in ("rollback_verified", "cleanup_verified"):
            record = dict(status="clean", rollback_verified=True, cleanup_verified=True)
            record[missing] = False
            with self.subTest(missing=missing), patch.object(drills, "_workspace", return_value=record):
                with self.assertRaisesRegex(AstraError, "^incomplete_recovery_drills$"):
                    drills.reliability()
