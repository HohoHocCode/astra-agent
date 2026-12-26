"""X01 admission, immutable controls and lifecycle on development history."""
from copy import deepcopy
from dataclasses import replace
import json
import unittest
from unittest.mock import call, patch

from astra.analysis_evidence import collect
from astra.analysis_fixture import inputs
from astra.experiment_registry import BASELINE, Lifecycle, admit, catalog, require_candidate
from astra.protocol import AstraError
from astra.self_analysis import review


class RegistryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.history = [collect(*inputs("A09", i)) for i in range(3)]
        cls.review = review([r for batch in cls.history for r in batch])
        cls.primary, cls.secondary = sorted(cls.review["proposals"], key=lambda p: p["cap"])

    def test_catalog_is_inert_and_detached(self):
        with patch("astra.experiment_registry.collect") as collector:
            snapshot = catalog()
            collector.assert_not_called()
        self.assertEqual(json.loads(json.dumps(snapshot)), snapshot)
        spec, = snapshot["experiments"]
        self.assertEqual(spec["experiment_id"], "X01")
        self.assertEqual(spec["candidate_id"], "ROUTE_CONSISTENCY_V1")
        self.assertEqual(spec["baseline_revision"], "409b5a85c5f3d18e9c0601a15bab90f2e15991f5")
        spec["evidence"].clear()
        spec["accept"]["maximum_false_completions"] = 1
        snapshot["candidates"].append("CUSTOM")
        fresh = catalog()["experiments"][0]
        self.assertEqual(len(fresh["evidence"]), 3)
        self.assertEqual(fresh["accept"]["maximum_false_completions"], 0)
        with self.assertRaises(AstraError):
            require_candidate("CUSTOM")

    def test_candidates_are_exact_names(self):
        names = ["NO_OP", "CONTROLLED_REGRESSION", "ROUTE_CONSISTENCY_V1"]
        self.assertEqual(catalog()["candidates"], names)
        self.assertEqual([require_candidate(n) for n in names], names)
        for name in ("NO_OP ", "no_op", "custom.py", ["NO_OP"], None, True):
            with self.subTest(name=name), self.assertRaises(AstraError):
                require_candidate(name)

    def test_unknown_identity_stops_before_collection(self):
        with patch("astra.experiment_registry.collect") as collector:
            for experiment in ("X02", "X01 ", "x01", True, {}, None):
                with self.assertRaises(AstraError):
                    admit(experiment)
            for revision in (BASELINE[:7], BASELINE.upper(), "HEAD", True, None):
                with self.assertRaises(AstraError):
                    admit(revision=revision)
            collector.assert_not_called()

    def test_canonical_replay_uses_only_three_historical_variants(self):
        with patch("astra.experiment_registry.inputs", wraps=inputs) as observed:
            report = admit()
        self.assertEqual(observed.call_args_list, [call("A09", i) for i in range(3)])
        self.assertEqual(report, {**catalog()["experiments"][0], "replayed": 3})
        self.assertEqual(report["proposal_id"], "IMP-2537e92dc005437c")
        self.assertEqual(report["evidence"], ["668bf3c4513ae5f8", "6e52a3c979c8270e",
                                              "bf074b2a6785cb22"])
        self.assertEqual((report["cap"], report["regression_cap"]), (4, 12))
        self.assertEqual(report["accept"], self.primary["experiment"]["accept"])

    def test_supplied_proposal_is_data_only(self):
        supplied = json.loads(json.dumps(self.primary))
        report = admit("X01", proposal=supplied)
        self.assertEqual(supplied, self.primary)
        self.assertFalse(supplied["executable"])
        self.assertNotIn("change", report)
        self.assertEqual(report["accept"].pop("minimum_correct_gains"), 1)
        self.assertEqual(supplied, self.primary)
        self.assertEqual(catalog()["experiments"][0]["accept"]["minimum_correct_gains"], 1)

    def test_valid_twelve_call_proposal_cannot_authorize_x01(self):
        self.assertEqual(self.secondary["cap"], 12)
        with self.assertRaises(AstraError):
            admit(proposal=self.secondary)

    def test_reject_forged_or_executable_fields(self):
        with patch("astra.experiment_registry._replay", return_value=self.review):
            for changes in ({"id": self.secondary["id"]}, {"executable": True},
                            {"evidence": self.secondary["evidence"]}, {"command": "custom"},
                            {"candidate_id": "NO_OP"}, {"change": "custom.py"}, {"control": 1}):
                with self.subTest(changes=changes), self.assertRaises(AstraError):
                    admit(proposal={**self.primary, **changes})
            for value in ({}, False, 0, []):
                with self.assertRaises(AstraError):
                    admit(proposal=value)

    def test_nested_gates_and_types_are_frozen(self):
        with patch("astra.experiment_registry._replay", return_value=self.review):
            for group, key, value in (("accept", "minimum_correct_gains", True),
                                      ("accept", "maximum_lost_correct", False),
                                      ("accept", "maximum_lost_refusals", 1),
                                      ("limits", "sequential", 1), ("limits", "calls", 12),
                                      ("limits", "code", "custom")):
                proposal = deepcopy(self.primary)
                proposal["experiment"][group][key] = value
                with self.subTest(key=key), self.assertRaises(AstraError):
                    admit(proposal=proposal)

    def test_no_missing_cells_or_repeated_origins(self):
        first, second, third = self.history
        for batches in ([first[:-1], second, third], [first, second, first]):
            with patch("astra.experiment_registry.collect", side_effect=batches):
                with self.assertRaises(AstraError):
                    admit()

    def test_even_a_matching_reference_needs_a_reproduced_control(self):
        first, second, third = self.history
        row = first[0]
        changed = replace(row, masked=replace(row.masked, calls=3))
        self.assertEqual(changed.ref, row.ref)
        with patch("astra.experiment_registry.collect", side_effect=[[changed, *first[1:]], second, third]):
            with self.assertRaisesRegex(AstraError, "experiment_evidence_mismatch"):
                admit()

    def test_review_must_return_one_canonical_proposal(self):
        for proposals in ([], [self.primary, self.primary], [self.secondary]):
            finding = {**self.review, "proposals": proposals}
            with patch("astra.experiment_registry._replay", return_value=finding):
                with self.assertRaises(AstraError):
                    admit()


class LifecycleTests(unittest.TestCase):
    stages = ["REGISTERED", "VALIDATED", "PREFLIGHT", "PREPARED", "BASELINE_RUNNING",
              "CANDIDATE_RUNNING", "EVALUATING", "ROLLBACK", "CLEANUP", "REPORTED"]

    def advance(self, until):
        life = Lifecycle()
        for stage in self.stages[1:self.stages.index(until)+1]:
            self.assertEqual(life.step(stage), stage)
        return life

    def test_success_history_is_detached_and_terminal(self):
        life = self.advance("REPORTED")
        life.history.clear()
        self.assertEqual(life.history, self.stages)
        with self.assertRaises(AstraError):
            life.step("REGISTERED")

    def test_preparation_can_be_refused(self):
        for stage in self.stages[:3]:
            life = self.advance(stage)
            life.step("REJECTED")
            with self.assertRaises(AstraError):
                life.step("PREPARED")
            life.step("REPORTED")

    def test_interruption_must_rollback_and_clean_up(self):
        for stage in self.stages[:7]:
            life = self.advance(stage)
            life.step("INTERRUPTED")
            for skip in ("REPORTED", "CLEANUP", "CANDIDATE_RUNNING"):
                with self.assertRaises(AstraError):
                    life.step(skip)
            life.step("ROLLBACK")
            with self.assertRaises(AstraError):
                life.step("REPORTED")
            life.step("CLEANUP")
            life.step("REPORTED")

    def test_failed_run_can_discard_candidate_early(self):
        for stage in self.stages[3:7]:
            life = self.advance(stage)
            life.step("ROLLBACK")
            life.step("CLEANUP")
            life.step("REPORTED")
            self.assertEqual(life.state, "REPORTED")

    def test_no_skips_repeats_or_unregistered_actions(self):
        life = self.advance("PREPARED")
        before = life.history
        for stage in ("CANDIDATE_RUNNING", "PREPARED", "REJECTED", "APPLIED", None, True, []):
            with self.assertRaises(AstraError):
                life.step(stage)
            self.assertEqual(life.history, before)
