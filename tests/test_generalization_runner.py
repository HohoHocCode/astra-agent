"""Validate the experimental boundary on development data only."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from astra.diagnostics import Snapshot
from astra.experiment_registry import CANDIDATE
from astra.generalization_audit import Audit, quality
from astra.generalization_fixture import ALL, DEV, CHECK, sample
from astra.generalization_history import observation, prepare
from astra.generalization_registry import ARMS, bundle, inputs
from astra.generalization_runner import dispatch, markdown, schedule
from astra.protocol import AstraError
from astra.sandbox_transport import batch
from astra.sandbox_workspace import Sandbox


class ProtocolTests(TestCase):
    def test_complete_bounded_schedule(self):
        for keys in (DEV, ALL):
            plan = schedule(keys, 0)
            self.assertTrue(all(len(cells) <= 128 for _, _, cells in plan))
            self.assertEqual(len({(h, *cell) for h, _, cells in plan for cell in cells}),
                             len(keys)*24)

    def test_exact_reverse(self):
        def sequence(order):
            return [(h, policy, *cell) for h, policy, cells in schedule(ALL, order)
                    for cell in cells]
        self.assertEqual(sequence(1), list(reversed(sequence(0))))

    def test_reject_check_only(self):
        with self.assertRaisesRegex(AstraError, "unregistered_grid"):
            schedule(CHECK, 0)

    def test_invalid_order(self):
        with self.assertRaisesRegex(AstraError, "unregistered_grid"):
            schedule(DEV, True)

    def test_empty_preview(self):
        with patch("astra.generalization_runner.prepare", side_effect=AssertionError):
            result = dispatch("preview")
        self.assertTrue(result["dry_run"])
        self.assertEqual(result["planned_primary_runs"], 1536)

    def test_insufficient_ram_stops_before_setup(self):
        with patch("astra.sandbox_runner.snapshot", return_value=Snapshot(.25)), \
                patch("astra.generalization_runner.prepare", side_effect=AssertionError):
            result = dispatch("evaluate")
        self.assertEqual(result["verdict"], "INVALID_EXPERIMENT")
        self.assertIn("sandbox_memory_unavailable", markdown(result))
        self.assertFalse(result["verified"])

    def test_closed_inputs(self):
        with self.assertRaisesRegex(AstraError, "invalid_generalization_keys"):
            inputs(DEV[:-1])

    def test_no_deploy(self):
        with self.assertRaisesRegex(AstraError, "unknown_generalization_action"):
            dispatch("install")

    def test_changed_adapter(self):
        sources, additions, grader = bundle()
        sources["worker.py"] = b"changed"
        with patch("astra.generalization_registry.material",
                   return_value=(sources, additions, grader)), \
                self.assertRaisesRegex(AstraError, "x01_adapter_mismatch"):
            bundle()

    def test_oracle_not_in_sources(self):
        base, variant, grader = bundle()
        self.assertIn("generalization_check_labels.py", grader)
        self.assertTrue(set(p.split("/")[-1] for p in base | variant).isdisjoint(grader))
        self.assertNotIn("src/astra/candidate_strategy.py", base)


class WorkerTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = "Y01"
        cls.data = sample(cls.key)
        cls.items = {cls.key: cls.data}
        with Sandbox(*bundle()) as box:
            bank = prepare(cls.items, box.state)
            cls.raw = {}
            for policy, arms in ((None, ARMS[:2]), (CANDIDATE, ARMS[2:])):
                jobs = [(observation(cls.data, bank[cls.key], "controlled", 0, a), 4, a)
                        for a in arms]
                cls.raw.update(zip(arms, batch(box, jobs, policy), strict=True))
        assert box.cleanup_verified

    def add(self, audit, arm, packet=None):
        audit.add(self.key, 4, 0, arm, "controlled", *(packet or self.raw[arm]))

    def test_edge_read_accounting(self):
        self.assertEqual([self.raw[arm][0]["index_checks"] for arm in ARMS], [0, 0, 2, 2, 1, 1])

    def test_preserve_ranking_control(self):
        a, b = (self.raw[arm][0]["report"] for arm in ("hybrid", "index"))
        self.assertEqual(a["observations"], b["observations"])

    def test_attribution_requires_mask(self):
        with self.assertRaisesRegex(AstraError, "missing_matched_control"):
            self.add(Audit(self.items), "hybrid", (self.raw["hybrid"][0], None))

    def test_rejected_replay(self):
        audit = Audit(self.items)
        self.add(audit, "candidate")
        with self.assertRaisesRegex(AstraError, "duplicate_trial_cell"):
            self.add(audit, "candidate")

    def test_bad_signal_cost(self):
        packet = deepcopy(self.raw["candidate"])
        packet[0]["signal_ms"] = float("nan")
        with self.assertRaisesRegex(AstraError, "invalid_history_metrics"):
            self.add(Audit(self.items), "candidate", packet)

    def test_verified_new_answer(self):
        audit = Audit(self.items)
        for arm in ARMS:
            self.add(audit, arm)
        rows = list(audit.rows.values())
        baseline = quality(rows, (self.key,), "controlled", 4, "hybrid")
        result = quality(rows, (self.key,), "controlled", 4, "candidate")
        self.assertEqual((baseline["solved"], result["solved"]), (0, 1))
        self.assertEqual(result["false_completions"], 0)

    def test_altered_link(self):
        packet = deepcopy(self.raw["candidate"])
        packet[0]["report"]["links"][0]["line"] += 1
        with self.assertRaisesRegex(AstraError, "invalid_trial_proof"):
            self.add(Audit(self.items), "candidate", packet)

    def test_bad_time_cannot_reach_report(self):
        packet = deepcopy(self.raw["hybrid"])
        packet[0]["restore_ms"] = -1.0
        with self.assertRaisesRegex(AstraError, "invalid_history_metrics"):
            self.add(Audit(self.items), "hybrid", packet)

    def test_negative_mask_time(self):
        packet = deepcopy(self.raw["hybrid"])
        packet[1]["ms"] = -1.0
        with self.assertRaisesRegex(AstraError, "invalid_mask_measurement"):
            self.add(Audit(self.items), "hybrid", packet)

    def test_missing_live_evidence_on_failure(self):
        packet = deepcopy(self.raw["hybrid"])
        report = packet[0]["report"]
        self.assertFalse(report["verified"])
        self.assertTrue(report["evidence"])
        report.update(evidence=[], evidence_bytes=0)
        with self.assertRaisesRegex(AstraError, "missing_live_read"):
            self.add(Audit(self.items), "hybrid", packet)

    def test_injected_hint_cannot_be_counted_as_learned(self):
        audit = Audit(self.items)
        audit.add(self.key, 4, 0, "hybrid", "learned", *self.raw["hybrid"])
        with self.assertRaisesRegex(AstraError, "unbound_retrieval"):
            audit.check_sources({self.key: ({"lessons": []},)})

    def test_suppressed_hint_still_needs_provenance(self):
        packet = deepcopy(self.raw["candidate"])
        packet[0]["hint_target"] = "wrong"
        audit = Audit(self.items)
        self.add(audit, "candidate", packet)
        with self.assertRaisesRegex(AstraError, "unbound_retrieval"):
            audit.check_sources({self.key: (None,)})
