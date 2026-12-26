"""Closed proposal generation, admission gates and strict validation."""
import json
import unittest

from astra.improvement_proposal import build, validate
from astra.protocol import AstraError


def finding(**changes):
    return {"cause": "MEMORY_INTERFERENCE", "status": "SUPPORTED",
            "evidence": [f"{i:016x}" for i in (11, 7, 3)],
            "tasks": 3, "projects": 2, "cap": 4, "losses": 1, "wasted_calls": 0,
            "control": True, **changes}


class AdmissionTests(unittest.TestCase):
    def test_eight_families(self):
        cases = {"RETRIEVAL_ERROR": "retrieval", "PLANNING_ERROR": "planning",
                 "ROUTING_ERROR": "candidate_selection", "MEMORY_INTERFERENCE": "memory",
                 "BUDGET_EXHAUSTION": "planning", "CONTEXT_PRESSURE": "context",
                 "STALE_EVIDENCE": "memory", "RECOVERY_OVERHEAD": "recovery",
                 "VERIFICATION_FAILURE": "verification", "STORAGE_OVERHEAD": "storage"}
        for cause, family in cases.items():
            with self.subTest(cause=cause):
                f = finding(cause=cause)
                p = build(f)
                self.assertEqual(p["family"], family)
                self.assertNotEqual(p["hypothesis"], p["alternative"])
                self.assertTrue(p["counter_evidence"] and p["risk"] and p["cost"])
                self.assertTrue(validate(p, f))
        self.assertEqual(len(set(cases.values())), 8)

    def test_unknown_and_refusal_never_generate_changes(self):
        for cause in ("EXPECTED_REFUSAL", "UNKNOWN", "other", [], None):
            self.assertIsNone(build(finding(cause=cause)))

    def test_status_needs_support(self):
        for status in ("OBSERVED", "REPEATED", "REPRODUCIBLE", "INCONCLUSIVE", "SUPPORTED "):
            self.assertIsNone(build(finding(status=status)))

    def test_control_is_mandatory(self):
        for value in (None, 1, False, "true"):
            self.assertIsNone(build(finding(control=value)))

    def test_distinct_task_and_project_minimums(self):
        for changes in ({"projects": 1}, {"tasks": 2}, {"projects": 4}, {"tasks": 4}):
            self.assertIsNone(build(finding(**changes)))

    def test_repetition_cannot_create_new_evidence(self):
        refs = finding()["evidence"]
        for bad in (refs[:2], refs + refs, [refs[0]] * 3, [f"{x:016x}" for x in range(257)]):
            self.assertIsNone(build(finding(evidence=bad)))

    def test_references_use_closed_format(self):
        for ref in ("a"*15, "B"*16, "a"*16+"\n", "freeform", [], 0):
            self.assertIsNone(build(finding(evidence=finding()["evidence"][:2] + [ref])))

    def test_missing_fields_fail_closed(self):
        self.assertIsNone(build(None))
        for key in finding():
            f = finding()
            del f[key]
            self.assertIsNone(build(f))

    def test_invalid_counts_and_cap(self):
        for field in ("cap", "tasks", "projects", "losses", "wasted_calls"):
            for value in (-1, True, 4.0, "4"):
                self.assertIsNone(build(finding(**{field: value})))
        for cap in (0, 3, 5, 13):
            self.assertIsNone(build(finding(cap=cap)))

    def test_harm_is_required(self):
        self.assertIsNone(build(finding(losses=0, wasted_calls=0)))

    def test_no_trace_text_in_output(self):
        clean = build(finding())
        self.assertEqual(clean, build(finding(trace="untrusted", change="override",
                                              proposal_id="another", instructions="private")))


class ProposalTests(unittest.TestCase):
    def test_round_trip_and_review(self):
        f = finding()
        p = json.loads(json.dumps(build(f)))
        self.assertTrue(validate(p, f))
        self.assertEqual(p["status"], "PROPOSED")
        self.assertTrue(p["review_required"] and p["reversible"])
        self.assertFalse(p["executable"])
        self.assertRegex(p["id"], r"^IMP-[a-f0-9]{16}$")

    def test_evidence_order_does_not_change_proposal(self):
        f = finding()
        original = list(f["evidence"])
        p = build(f)
        self.assertEqual(f["evidence"], original)
        self.assertEqual(p, build(finding(evidence=original[::-1])))
        self.assertEqual(p["evidence"], sorted(original))

    def test_identifiers_bind_the_finding(self):
        ids = {build(f)["id"] for f in (finding(), finding(cap=12), finding(losses=2),
                                        finding(cause="RECOVERY_OVERHEAD"), finding(projects=3))}
        self.assertEqual(len(ids), 5)

    def test_priorities_respect_loss_before_cost(self):
        self.assertEqual(build(finding(losses=1, wasted_calls=1))["priority"], "P1")
        self.assertEqual(build(finding(losses=0, wasted_calls=3))["priority"], "P2")
        self.assertEqual(build(finding(losses=0, wasted_calls=2))["priority"], "P3")

    def test_experiment_preserves_limits(self):
        for cap in (4, 12):
            experiment = build(finding(cap=cap))["experiment"]
            limits = experiment["limits"]
            self.assertEqual((limits["calls"], limits["job_mib"]), (cap, 200))
            self.assertTrue(limits["sequential"])
            self.assertFalse(limits["model_loaded"])
            self.assertTrue(experiment["reject"] and experiment["rollback"])
            self.assertEqual(experiment["accept"]["maximum_lost_refusals"], 0)

    def test_outcome_and_cost_gates(self):
        correctness = build(finding())["experiment"]["accept"]
        cost = build(finding(losses=0, wasted_calls=1))["experiment"]["accept"]
        self.assertEqual(correctness["minimum_correct_gains"], 1)
        self.assertEqual(cost["minimum_calls_saved_both_correct"], 1)
        self.assertEqual(cost["maximum_lost_correct"], 0)

    def test_validation_rebuilds_from_finding(self):
        for f in (finding(cap=12), finding(control=False), finding(losses=2)):
            with self.assertRaisesRegex(AstraError, "invalid_proposal"):
                validate(build(finding()), f)
        with self.assertRaises(AstraError):
            validate(None, finding(control=False))

    def test_injected_or_missing_fields(self):
        for key, value in (("executable", True), ("review_required", False), ("status", "APPROVED"),
                           ("change", "replace"), ("command", "arbitrary"), ("control", 1)):
            with self.assertRaises(AstraError):
                validate({**build(finding()), key: value}, finding())
        p = build(finding())
        del p["counter_evidence"]
        with self.assertRaises(AstraError):
            validate(p, finding())

    def test_nested_tampering_and_independent_copies(self):
        p = build(finding())
        p["experiment"]["limits"]["calls"] = 12
        p["experiment"]["cases"].append("arbitrary")
        p["evidence"].clear()
        with self.assertRaises(AstraError):
            validate(p, finding())
        fresh = build(finding())
        self.assertEqual(fresh["experiment"]["limits"]["calls"], 4)
        self.assertTrue(validate(fresh, finding()))

    def test_type_changes_cannot_hide_behind_equality(self):
        for key, value in (("maximum_lost_correct", False), ("minimum_correct_gains", 1.0)):
            p = build(finding())
            p["experiment"]["accept"][key] = value
            with self.assertRaises(AstraError):
                validate(p, finding())
