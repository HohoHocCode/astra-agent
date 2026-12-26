"""Isolated checks for evidence accounting, causal comparisons and recommendations."""
import unittest

from astra.experience_quality import attribute, quality, recommend
from astra.protocol import AstraError


def result(calls=5, revisions=0, **changes):
    return {"correct": True, "verified": True, "status": "completed", "calls": calls,
            "revisions": revisions, "cap": 12, **changes}


def compare(candidate, control, *, recovered=False):
    return attribute(candidate, control, applied=True, recovered=recovered)


def summary(*pairs, **changes):
    params = {"origins": ("a",), "created": 100, "now": 100, "valid": True, "compatible": True}
    return quality(iter(pairs), **{**params, **changes})


class ContributionTests(unittest.TestCase):
    def test_direct_and_fewer_calls(self):
        pair = compare(result(), result(8, 2))
        self.assertEqual((pair["event"], pair["verdict"]), ("DIRECT", "HELPFUL"))
        self.assertEqual((pair["calls_saved"], pair["revisions_saved"]), (3, 2))

    def test_accuracy_wins_over_false_economy(self):
        early = result(4, correct=False, verified=False, status="budget_exhausted")
        self.assertEqual(compare(result(), early)["verdict"], "HELPFUL")
        worse = compare(early, result())
        self.assertEqual((worse["event"], worse["verdict"]), ("FAILED", "HARMFUL"))

    def test_calls_then_revisions_break_ties(self):
        for calls, revisions, verdict in ((4, 2, "HELPFUL"), (5, 1, "NEUTRAL"),
                                          (5, 2, "HARMFUL"), (5, 0, "HELPFUL")):
            with self.subTest(calls=calls, revisions=revisions):
                self.assertEqual(compare(result(calls, revisions), result(5, 1))["verdict"], verdict)

    def test_recovery_hides_cost_if_only_final_status_is_used(self):
        pair = compare(result(8, 1), result(), recovered=True)
        self.assertEqual((pair["event"], pair["verdict"]), ("RECOVERED", "HARMFUL"))
        self.assertEqual((pair["calls_saved"], pair["revisions_saved"]), (-3, -1))

    def test_recovery_cannot_claim_direct_credit(self):
        pair = compare(result(5, 1), result(7), recovered=True)
        self.assertEqual((pair["event"], pair["verdict"]), ("RECOVERED", "UNKNOWN"))

    def test_unverified_or_noncompletion_cannot_claim_direct_credit(self):
        for candidate in (result(4, verified=False), result(4, status="refused", verified=False)):
            self.assertEqual(compare(candidate, result())["verdict"], "UNKNOWN")

    def test_two_incorrect_runs_preserve_cost_without_credit(self):
        pair = compare(result(4, correct=False), result(7, correct=False), recovered=True)
        self.assertEqual((pair["verdict"], pair["calls_saved"]), ("UNKNOWN", 3))
        metrics = summary(pair)
        self.assertEqual((metrics["failures"], metrics["recovered"], metrics["direct"]), (1, 1, 0))

    def test_ignored_suggestion_has_no_cost_attribution(self):
        pair = attribute(result(), result(8), applied=False, recovered=False)
        self.assertEqual((pair["event"], pair["verdict"]), ("NOT_APPLIED", "NOT_APPLIED"))
        self.assertIsNone(pair["calls_saved"])
        self.assertIsNone(pair["revisions_saved"])

    def test_missing_history_does_not_imply_success(self):
        missing = compare(None, None)
        self.assertEqual((missing["event"], missing["verdict"]), ("UNKNOWN", "UNKNOWN"))
        observed = compare(result(), None)
        self.assertEqual((observed["event"], observed["verdict"]), ("DIRECT", "UNKNOWN"))
        self.assertIsNone(observed["calls_saved"])

    def test_invalid_or_mismatched_controls_are_unscored(self):
        for control in (result(4, cap=4), result(True), result(13), result(8, 3),
                        result(correct=1), result(verified=None), {}):
            pair = compare(result(), control)
            self.assertEqual(pair["verdict"], "UNKNOWN")
            self.assertIsNone(pair["calls_saved"])


class QualityTests(unittest.TestCase):
    def setUp(self):
        self.helpful = compare(result(), result(8))
        self.harmful = compare(result(7, 1), result(), recovered=True)

    def test_coverage_counts_applications_once(self):
        skipped = attribute(None, None, applied=False, recovered=False)
        metrics = summary(self.helpful, self.harmful, skipped, compare(result(), None))
        self.assertEqual((metrics["applications"], metrics["not_applied"], metrics["unknown"]), (3, 1, 1))
        self.assertEqual((metrics["evaluated"], metrics["paired"], metrics["coverage"]), (2, 2, 2/3))
        self.assertEqual((metrics["calls_saved"], metrics["revisions_saved"]), (1, -1))

    def test_empty_history_has_no_coverage_estimate(self):
        metrics = summary()
        self.assertIsNone(metrics["coverage"])
        self.assertEqual(recommend(metrics, "ACTIVE"), "MONITOR")

    def test_repeated_usage_does_not_multiply_support(self):
        origins = iter(("first", "first", "second", "first"))
        metrics = summary(*([self.helpful] * 10), origins=origins)
        self.assertEqual((metrics["applications"], metrics["independent_support"]), (10, 2))

    def test_evidence_and_contract_override_history(self):
        for valid, compatible, decision in ((False, True, "QUARANTINE"), (True, False, "STALE"),
                                             (False, False, "QUARANTINE")):
            metrics = summary(self.helpful, valid=valid, compatible=compatible)
            self.assertEqual(recommend(metrics, "ACTIVE"), decision)

    def test_inactive_strategies_stay_inactive(self):
        expected = {"CANDIDATE": "REVALIDATE", "VALIDATED": "REVALIDATE", "DISPUTED": "SUSPEND",
                    "STALE": "STALE", "ARCHIVED": "ARCHIVE", "QUARANTINED": "QUARANTINE",
                    "unexpected": "QUARANTINE"}
        for state, decision in expected.items():
            self.assertEqual(recommend(summary(self.helpful), state), decision)

    def test_repeated_harm_and_conflicting_results(self):
        for pairs, decision in (((self.harmful,), "SUSPEND"), ((self.harmful, self.harmful), "ARCHIVE"),
                                ((self.helpful, self.harmful), "MONITOR")):
            self.assertEqual(recommend(summary(*pairs), "ACTIVE"), decision)

    def test_age_alone_requests_review(self):
        for seconds, decision in ((30*86400-1, "KEEP"), (30*86400, "REVALIDATE"),
                                  (90*86400, "REVALIDATE")):
            metrics = summary(self.helpful, now=100+seconds)
            self.assertEqual(recommend(metrics, "ACTIVE"), decision)

    def test_clock_reversal_requires_review(self):
        metrics = summary(self.helpful, now=99)
        self.assertEqual((metrics["age_days"], metrics["clock_skew"]), (0, True))
        self.assertEqual(recommend(metrics, "ACTIVE"), "REVALIDATE")

    def test_ambiguous_types_and_invalid_origins_fail_closed(self):
        for changes in ({"created": -1}, {"now": False}, {"valid": 1}, {"origins": ("",)}):
            with self.assertRaises(AstraError):
                summary(**changes)
        with self.assertRaises(AstraError):
            attribute(None, None, applied=1, recovered=False)
