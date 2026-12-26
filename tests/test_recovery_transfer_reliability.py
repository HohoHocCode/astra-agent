"""Fault guards for the G host, frozen worker and disposable copies."""
from collections import Counter
from copy import deepcopy
import unittest
from unittest.mock import patch

from astra import recovery_transfer_reliability as drills
from astra.protocol import AstraError


def _packet():
    data = dict(drills.sample("G01"), order=0)
    jobs = [(data, 6, "adaptive")]
    packet = drills._batch(dict(policy=None, jobs=jobs))
    (raw, _), = drills._match(packet, jobs)
    return data, packet, raw


def _grid_rows():
    data, _, raw = _packet()
    row, _ = drills.grade("G01", 6, 0, "adaptive", data, raw)
    return drills._rows(row)


class TransferReliabilityTests(unittest.TestCase):
    def test_all_fault_groups_and_recovery_flags(self):
        report = drills.reliability()
        self.assertEqual((report["drills"], report["passed"]), (24, 24))
        cases = report["cases"]
        self.assertEqual(len({c["name"] for c in cases}), 24)
        self.assertEqual(Counter(c["group"] for c in cases),
                         dict(leakage=4, baseline=3, pairing=4, evidence=4,
                              metrics=3, order=3, workspace=3))
        self.assertTrue(all(c["passed"] is True for c in cases))
        for flag in ("verified", "cleanup_verified", "rollback_verified"):
            self.assertIs(report[flag], True)

    def test_worker_rejects_all_four_host_fields(self):
        events = []
        data = dict(drills.sample("G01"), order=0)
        drills._leakage(events, data)
        self.assertEqual({e["name"] for e in events}, {"key", "split", "label", "family"})
        self.assertEqual({e["observed"] for e in events}, {"invalid_recovery_request"})
        self.assertEqual(data, dict(drills.sample("G01"), order=0))

    def test_baseline_faults_are_isolated_and_restore_the_loader(self):
        original = drills.registry._load
        before = drills.registry.frozen()
        events = []
        drills._baseline(events)
        self.assertIs(drills.registry._load, original)
        self.assertEqual(drills.registry.frozen(), before)
        self.assertEqual({e["name"] for e in events},
                         {"recovery_controller", "recovery_worker", "recovery_strategies"})
        self.assertEqual({e["observed"] for e in events}, {"recovery_transfer_baseline_changed"})

    def test_preexisting_baseline_change_cannot_count_as_a_drill(self):
        events = []
        with patch.object(drills.registry, "_load", return_value=b"unexpected"):
            with self.assertRaisesRegex(AstraError, "^recovery_transfer_baseline_changed$"):
                drills._baseline(events)
        self.assertEqual(events, [])

    def test_packet_only_matches_original_job(self):
        data, packet, raw = _packet()
        events = []
        drills._pairing(events, data, packet)
        self.assertEqual({e["name"] for e in events},
                         {"project_identity", "source_bytes", "call_cap", "arm_identity"})
        self.assertEqual({e["observed"] for e in events}, {"trial_identity_mismatch"})
        self.assertEqual(drills._match(packet, [(data, 6, "adaptive")]), [(raw, None)])

    def test_evidence_faults_leave_original_proof_intact(self):
        data, _, raw = _packet()
        before = deepcopy(raw)
        events = []
        drills._evidence(events, data, raw)
        self.assertEqual(raw, before)
        self.assertEqual({e["observed"] for e in events},
                         {"unread_evidence", "invalid_citation", "missing_live_read",
                          "invalid_trial_proof"})
        row, _ = drills.grade("G01", 6, 0, "adaptive", data, raw)
        self.assertTrue(row["correct"] and row["proof_ok"])

    def test_missing_duplicate_and_impossible_denominators(self):
        rows = _grid_rows()
        events = []
        drills._metrics(events, rows)
        self.assertEqual({e["observed"] for e in events},
                         {"incomplete_recovery_grid", "duplicate_recovery_cell",
                          "bad_transfer_ratio"})
        self.assertIsNone(drills.ratio(0, 0))
        self.assertEqual(len(drills._grid(rows, ("G01",))), 30)

    def test_order_mismatch_is_separate_from_timing_variance(self):
        rows = _grid_rows()
        for row in rows:
            if row["order"]:
                row["ms"] += 1.0
        events = []
        drills._orders(events, rows)
        self.assertEqual({e["name"] for e in events}, {"signature", "calls", "index_checks"})
        self.assertEqual({e["observed"] for e in events}, {"recovery_order_mismatch"})
        self.assertEqual(len(drills._grid(rows, ("G01",))), 30)

    def test_incomplete_cleanup_or_rollback_blocks_success(self):
        clean = dict(status="clean", remaining_files=0, remaining_directories=0,
                     rollback_verified=True, cleanup_verified=True)
        for field, value in (("remaining_files", 1), ("remaining_directories", 1),
                             ("rollback_verified", False), ("cleanup_verified", False)):
            events = []
            with patch.object(drills, "_workspace", return_value={**clean, field: value}):
                with self.assertRaisesRegex(AstraError, "^transfer_cleanup_failed$"):
                    drills._interruptions(events)
            self.assertEqual(events, [])

    def test_accepted_leak_stops_before_recording_a_pass(self):
        events = []
        with patch.object(drills, "_trial", return_value={}):
            with self.assertRaisesRegex(AstraError, "^recovery_fault_accepted$"):
                drills._leakage(events, dict(drills.sample("G01"), order=0))
        self.assertEqual(events, [])

    def test_unrelated_error_cannot_pass_an_order_drill(self):
        rows = _grid_rows()
        events = []
        with patch.object(drills, "_grid", side_effect=AstraError("invalid_recovery_row")):
            with self.assertRaisesRegex(AstraError, "^unexpected_recovery_error$"):
                drills._orders(events, rows)
        self.assertEqual(events, [])

    def test_missing_group_blocks_report(self):
        with patch.object(drills, "_interruptions", return_value=None):
            with self.assertRaisesRegex(AstraError, "^incomplete_transfer_drills$"):
                drills.reliability()
