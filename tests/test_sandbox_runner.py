"""X01 plumbing, parity and independent trial verification on development examples."""
from copy import deepcopy
import subprocess
import unittest
from unittest.mock import Mock, patch

from astra import sandbox_runner as runner
from astra import sandbox_transport as wire
from astra.candidate_strategy import keep_original
from astra.diagnostics import Snapshot
from astra.experiment_registry import CANDIDATE
from astra.memory_schema import digest
from astra.protocol import AstraError
from astra.sandbox_fixture import ALL, CHECK, DEV, ORIGINS, sample
from astra.sandbox_grader import attribution, grade, score
from astra.sandbox_labels import label
from astra.sandbox_workspace import Sandbox


class Registration(unittest.TestCase):
    def test_disjoint_samples(self):
        self.assertEqual((len(DEV), len(CHECK), len(ALL)), (16, 16, 32))
        self.assertEqual(set(DEV).union(CHECK), set(ALL))
        self.assertFalse(set(ORIGINS).intersection(ALL))
        self.assertEqual(len(set(sample(k)["project"] for k in ALL)), 32)

    def test_no_oracle_in_input(self):
        for k in DEV:
            self.assertEqual(set(sample(k)), {"files", "project", "query", "route", "seed"})

    def test_stale_version(self):
        case = sample("X21")
        self.assertNotEqual(case["seed"], case["files"])
        self.assertEqual(set(case["seed"]), set(case["files"]))

    def test_negative_labels(self):
        for k, status in (("X29", "insufficient_evidence"), ("X30", "unsafe_task")):
            case = sample(k)
            self.assertEqual(label(k, case["project"], case["query"]), (status, []))

    def test_signal_truth_table(self):
        for left in (False, True):
            for right in (False, True):
                self.assertEqual(keep_original(CANDIDATE, left, right), left and not right)

    def test_non_boolean_signal(self):
        with self.assertRaisesRegex(AstraError, "invalid_route_signal"):
            keep_original(CANDIDATE, 1, False)

    def test_bad_strategy(self):
        with self.assertRaisesRegex(AstraError, "unknown_candidate"):
            keep_original("other", True, False)

    def test_unregistered_trial(self):
        with self.assertRaisesRegex(AstraError, "unregistered_trial"):
            runner._trial(CHECK, CANDIDATE)

    def test_bad_calibration_keys(self):
        with self.assertRaisesRegex(AstraError, "invalid_control_split"):
            runner._trial(ALL, "NO_OP")

    def test_unknown_operation(self):
        with self.assertRaisesRegex(AstraError, "unknown_sandbox_action"):
            runner.dispatch("promote")

    def test_no_cleanup_claim_on_list(self):
        with patch.object(runner, "admit", side_effect=AssertionError):
            self.assertIsNone(runner.dispatch("list")["cleanup_verified"])

    def test_low_memory_before_replay(self):
        for available in (None, .25):
            with patch.object(runner, "snapshot", return_value=Snapshot(available)), \
                    patch.object(runner, "admit", side_effect=AssertionError), \
                    self.assertRaisesRegex(AstraError, "sandbox_memory_unavailable"):
                runner.preflight()

    def test_material_separation(self):
        base, addition, grader = wire.material()
        self.assertEqual(len(base), 32)
        self.assertEqual(set(addition), {"src/astra/candidate_strategy.py"})
        self.assertIn("sandbox_labels.py", grader)
        self.assertFalse({p.split("/")[-1] for p in base | addition} & set(grader))

    def test_wrong_revision_bytes(self):
        with patch.object(wire, "_load", return_value=b"changed"), \
                self.assertRaisesRegex(AstraError, "baseline_mismatch"):
            wire.material()


class Grading(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with Sandbox(*wire.material()) as box:
            jobs = [(sample("X05"), 4, "hybrid")]
            ((cls.good, cls.shadow),) = wire.batch(box, jobs, None)
            ((cls.index, _), (cls.candidate, _)) = wire.batch(
                box, [(sample("X01"), 4, arm) for arm in ("index", "candidate")], CANDIDATE)
        assert box.cleanup_verified

    def test_mask_matched(self):
        old, masked = [grade("X05", 4, 0, "hybrid", row)
                       for row in (self.good, self.shadow)]
        self.assertEqual(attribution(old, masked), "helpful")
        self.assertNotEqual(old["first"], masked["first"])

    def test_current_source_verification(self):
        row = deepcopy(self.good)
        row["report"]["evidence"][0]["callees"] = []
        with self.assertRaisesRegex(AstraError, "invalid_trial_proof"):
            grade("X05", 4, 0, "hybrid", row)

    def test_edge_witness(self):
        row = deepcopy(self.good)
        row["report"]["links"][0]["line"] += 1
        with self.assertRaisesRegex(AstraError, "invalid_trial_proof"):
            grade("X05", 4, 0, "hybrid", row)

    def test_missing_read(self):
        row = deepcopy(self.good)
        row["report"]["observations"][-1]["step"] = "other"
        with self.assertRaisesRegex(AstraError, "unread_evidence"):
            grade("X05", 4, 0, "hybrid", row)

    def test_no_hidden_extra_call(self):
        row = deepcopy(self.good)
        row["report"]["calls"] -= 1
        with self.assertRaisesRegex(AstraError, "invalid_trial_trace"):
            grade("X05", 4, 0, "hybrid", row)

    def test_missing_control(self):
        with self.assertRaisesRegex(AstraError, "missing_matched_control"):
            score([("X05", 4, 0, "hybrid", self.good, None)])

    def test_equal_signal_cost(self):
        rows, costs = score([("X01", 4, 0, "index", self.index, None),
                             ("X01", 4, 0, "candidate", self.candidate, None)])
        self.assertEqual([r["index_checks"] for r in rows], [2, 2])
        self.assertEqual([r["correct"] for r in rows], [False, True])
        self.assertEqual(costs["index_scanned"], costs["candidate_scanned"])

    def test_signal_cost_drift(self):
        bad = dict(self.candidate, scanned=0)
        with self.assertRaisesRegex(AstraError, "signal_cost_mismatch"):
            score([("X01", 4, 0, "index", self.index, None),
                   ("X01", 4, 0, "candidate", bad, None)])

    def test_repeated_refusal_identity(self):
        jobs = [(sample("X30"), 4, arm) for arm in ("stateless", "hybrid")]
        with self.assertRaisesRegex(AstraError, "trial_identity_mismatch"):
            wire._match([[digest(*jobs[0]), {}, None]] * 2, jobs)

    def test_timeout(self):
        child = Mock()
        child.communicate.side_effect = subprocess.TimeoutExpired("worker", 40)
        with self.assertRaisesRegex(AstraError, "sandbox_timeout"):
            wire._communicate(child, b"")

    def test_invalid_payload(self):
        child = Mock(returncode=0)
        child.communicate.return_value = b"not json", None
        with self.assertRaisesRegex(AstraError, "sandbox_invalid_output"):
            wire._communicate(child, b"")

    def test_no_qualification_on_reproduction(self):
        self.assertEqual(runner._decision({"verdict": "QUALIFIED"}, {}), "INCONCLUSIVE")

    def test_check_needed_even_if_pooled_gain(self):
        win = {"verdict": "QUALIFIED"}
        split = {"dev": win, "check": {"verdict": "INCONCLUSIVE"}}
        self.assertEqual(runner._decision(win, split), "INCONCLUSIVE")

    def test_block_development_loss(self):
        win = {"verdict": "QUALIFIED"}
        split = {"dev": {"verdict": "REGRESSION"}, "check": win}
        self.assertEqual(runner._decision(win, split), "REGRESSION")
