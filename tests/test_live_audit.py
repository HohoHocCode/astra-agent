"""Native-ledger joins without starting the engine or reading local data."""
import json
import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from astra import live_audit as module
from astra.protocol import CONTEXT, MODEL, AstraError


class AuditTests(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.base = Path(root.name).resolve()
        self.ledger = self.base / "runs"
        self.ledger.mkdir()
        self.stamp = 1800000000000000000
        self.folder = self.base / f"session_{self.stamp+1}"
        self.folder.mkdir()
        self.sensor = self.folder / "sensor.jsonl"
        self.log = self.ledger / f"public-{self.stamp}.jsonl"
        self.log.write_text('{"release": {}}\n')
        self.rows = [dict(key="turn1", prompt=10, cached=5, generated=8, calls=0,
                          offered=2, accepted=1, prefill_ms=2, decode_ms=3, total_s=2,
                          visible_s=1, server_ttft_s=1, wall_s=1)]
        self.guard = dict(peak_temp_c=55, peak_vram_mib=5100, min_avail_phys_gib=2,
                          min_commit_margin_gib=2, min_c_free_gib=10, max_gap_s=.2)
        self.data = dict(run="astra", turns=self.rows, guard=self.guard, auth_rejected=401, job=0)
        self.record = self.folder / "complete.json"
        self.record.write_text(json.dumps(self.data))
        self.sensor.write_text("".join(json.dumps(dict(phase=phase, active=True,
                                                         gpu=dict(util_gpu_pct=value))) + "\n"
                                       for phase, value in [("loaded", 100), ("trial:turn1", 50),
                                                            ("trial:turn1", 80), ("trim:turn1", 0)]))

    def test_join_needs_both_exact_guard_and_all_requests(self):
        self.assertEqual(module.matching(self.base, self.stamp, self.rows, self.guard), self.folder)
        for fields in (dict(turns=[]), dict(job=1), dict(auth_rejected=200),
                       dict(run="other"), dict(guard=dict(self.guard, peak_temp_c=60))):
            self.record.write_text(json.dumps(dict(self.data, **fields)))
            with self.assertRaisesRegex(AstraError, "audit_match"):
                module.matching(self.base, self.stamp, self.rows, self.guard)

    def test_multiple_possible_matches_are_rejected(self):
        extra = self.base / f"session_{self.stamp+2}"
        extra.mkdir()
        (extra / "complete.json").write_text(json.dumps(self.data))
        with self.assertRaisesRegex(AstraError, "audit_match"):
            module.matching(self.base, self.stamp, self.rows, self.guard)

    def test_only_active_trial_utilization_and_known_phases(self):
        self.assertEqual(module.utilization(self.folder, ["turn1", "turn2"]), ([50, 80], 1))
        with self.assertRaisesRegex(AstraError, "audit_phase"):
            module.utilization(self.folder, ["turn3"])
        for value in (True, -1, 100.1, None):
            self.sensor.write_text(json.dumps(dict(phase="trial:turn1", active=True,
                                                   gpu=dict(util_gpu_pct=value))))
            with self.assertRaisesRegex(AstraError, "audit_utilization"):
                module.utilization(self.folder, ["turn1"])

    def test_exclusions_and_predictions_are_never_exported_as_accuracy(self):
        data = dict(startup_including_checks_s=30)
        results = [dict(rows=self.rows, result=dict(ok=True, prediction="private answer"))]
        release = dict(guard=self.guard, cross_checked=False)
        aborted = self.ledger / f"public-{self.stamp+2}.jsonl"
        aborted.write_text(json.dumps(dict(aborted=True, error="arbitrary message")))
        with (patch.object(module, "RUNS", self.ledger),
              patch.object(module, "read_run", return_value=(data, results, release)) as read):
            out = module.audit(self.base)
        read.assert_called_once_with(self.log.name)
        self.assertEqual(out["trial_gpu_pct"]["mean"], 65)
        self.assertEqual(out["excluded"], {"other": 1})
        self.assertNotIn("success", out["timing"])
        self.assertNotIn("private answer", json.dumps(out))
        self.assertNotIn("arbitrary message", json.dumps(out))

    def test_function_generation_is_audited_without_claiming_task_success(self):
        proposal = self.log.with_name(f"improve-{self.stamp}.jsonl")
        self.log.rename(proposal)
        data = dict(model=MODEL, context=CONTEXT, startup_including_checks_s=30)
        results = [dict(rows=self.rows, result=dict(ok=True, reason="ungraded",
                                                    prediction="ungraded proposal"))]
        sample = data, results, dict(guard=self.guard, cross_checked=False)
        with (patch.object(module, "RUNS", self.ledger),
              patch.object(module, "read_run", return_value=sample)):
            audit = module.audit(self.base)
        self.assertEqual(audit["operations"], {"improve": 1})
        with patch.object(sys, "path", sys.path.copy()):
            summary = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                                         "scripts/live_summary.py"))["summary"]
        with patch.dict(summary.__globals__, read_run=lambda name: sample):
            report = summary([proposal.name])["measurements"]
        self.assertEqual(report["completed"], 1)
        self.assertNotIn("success", report)
        self.assertNotIn("seconds_per_success", report)
        self.assertNotIn("ungraded proposal", json.dumps([report, audit]))
