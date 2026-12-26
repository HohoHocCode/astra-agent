"""Development dossiers only. No check labels participate in decisions."""
from dataclasses import replace
import json
import unittest
from unittest.mock import patch

from astra.analysis_evidence import collect
from astra.analysis_fixture import ALL, CHECK, DEV, inputs
from astra.analysis_labels import tally
from astra.cause_analysis import analyze, harm, index_rows, symptoms, witness
from astra.protocol import AstraError
from astra.self_analysis import _grade, evaluate, markdown, review


def history(key, variants=3):
    return [r for i in range(variants) for r in collect(*inputs(key, i))]


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.memory = history("A09")

    def test_split_and_valid_inputs(self):
        self.assertEqual(len(ALL), 32)
        self.assertFalse(set(DEV) & set(CHECK))
        self.assertEqual(len(DEV), len(CHECK))
        for key, variant in (("A00", 0), ("A01", True), ("A01", 4)):
            with self.assertRaises(AstraError):
                inputs(key, variant)

    def test_no_source_or_grader_fields(self):
        encoded = json.dumps([r.public() for r in self.memory])
        for s in ("A09", "src/", "Trace calls", "preview", "target", "grade", "seed", "expected"):
            self.assertNotIn(s, encoded)
        self.assertEqual(len({r.ref for r in self.memory}), 12)

    def test_cost_is_observed_and_never_drives_identity(self):
        r = self.memory[0]
        self.assertGreater(r.hybrid.elapsed_ms, 0)
        self.assertEqual(r.ref, replace(r, hybrid=replace(r.hybrid, elapsed_ms=1234)).ref)
        for value in (-1, float("nan"), float("inf"), True):
            with self.assertRaises(AstraError):
                replace(r.hybrid, elapsed_ms=value)

    def test_invalid_calls_and_days(self):
        r = self.memory[0]
        with self.assertRaises(AstraError):
            replace(r, day=2)
        with self.assertRaises(AstraError):
            replace(r, hybrid=replace(r.hybrid, calls=5))
        with self.assertRaises(AstraError):
            replace(r.hybrid, calls=True)

    def test_dangling_mask_fails_closed(self):
        with self.assertRaises(AstraError):
            replace(self.memory[0], masked=None)

    def test_missing_or_illegal_data(self):
        for rows in ([], [None], [{}]):
            with self.assertRaises(AstraError):
                index_rows(rows)
        with self.assertRaises(AstraError):
            replace(self.memory[0], project="raw path")

    def test_exact_duplicates_count_once(self):
        self.assertEqual(review(self.memory)["proposals"], review(self.memory * 3)["proposals"])
        p = review(self.memory)["patterns"][0]
        self.assertEqual((p["occurrences"], p["tasks"], p["projects"]), (6, 3, 3))

    def test_reject_contradictory_cell(self):
        r = self.memory[0]
        with self.assertRaisesRegex(AstraError, "conflicting_observations"):
            review([r, replace(r, ranking="single")])

    def test_short_failed_attempt_earns_no_savings(self):
        h = self.memory[0].hybrid
        self.assertFalse(h.verified)
        self.assertEqual(harm(replace(h, calls=2), h), (0, 0))
        self.assertEqual(harm(h, self.memory[0].masked), (1, 0))

    def test_two_caps_are_separate_proposals(self):
        low, high = review(self.memory)["proposals"]
        self.assertEqual((low["cap"], low["priority"], low["losses"]), (4, "P1", 3))
        self.assertEqual((high["cap"], high["priority"], high["wasted_calls"]), (12, "P2", 6))
        self.assertTrue(set(low["evidence"]).isdisjoint(high["evidence"]))

    def test_unobserved_oracle_and_order_invariance(self):
        with patch("astra.analysis_labels.tally", side_effect=AssertionError):
            before = review(self.memory)
            after = review(self.memory[::-1])
        self.assertEqual(before, after)

    def test_corrupted_citations_cannot_be_exported(self):
        broken = analyze(self.memory)
        broken["patterns"][0]["paired_links"].append("missing")
        with patch("astra.self_analysis.analyze", return_value=broken):
            with self.assertRaisesRegex(AstraError, "missing_observation"):
                review(self.memory)

    def test_too_few_sources_even_with_many_rows(self):
        r = review(self.memory[:8]*5)
        self.assertEqual(r["status"], "INSUFFICIENT_EVIDENCE")
        self.assertFalse(r["proposals"])

    def test_one_project_many_goals(self):
        common = self.memory[0].project
        r = review([replace(row, project=common) for row in self.memory])
        self.assertEqual(r["patterns"][0]["status"], "REPEATED")
        self.assertFalse(r["proposals"])


class DiagnosisTests(unittest.TestCase):
    def test_real_ambiguity_controls(self):
        for k, cause in (("A02", "RETRIEVAL_ERROR"), ("A06", "ROUTING_ERROR")):
            result = review(history(k))
            self.assertEqual(result["causes"], [cause])
            self.assertTrue(all(p["comparison"] == "alternate" for p in result["patterns"]))

    def test_control_requires_stable_snapshot(self):
        rows = history("A14", 1)
        self.assertEqual(witness(rows[0], index_rows(rows))["control"], "cap_12")
        changed = [r if r.cap == 4 else replace(r, snapshot="0"*16) for r in rows]
        self.assertFalse(analyze(changed)["patterns"])

    def test_all_budget_development_chains_reachable(self):
        for key in ("A13", "A14"):
            rows = history(key)
            self.assertTrue(all(r.hybrid.verified and r.hybrid.calls > 4 for r in rows if r.cap == 12))
            self.assertEqual(review(rows)["causes"], ["BUDGET_EXHAUSTION"])
            self.assertFalse(review([r for r in rows if r.cap == 4])["proposals"])

    def test_payload_overflow_despite_raw_size(self):
        rows = history("A17")
        self.assertTrue(all(r.overflow and r.symbol.verified for r in rows))
        self.assertEqual(review(rows)["causes"], ["CONTEXT_PRESSURE"])

    def test_stale_requires_prior_benefit(self):
        rows = history("A21")
        self.assertEqual(review(rows)["causes"], ["STALE_EVIDENCE"])
        self.assertFalse(analyze([r for r in rows if r.day == 7])["patterns"])
        self.assertFalse(any(r.hybrid.applied for r in rows if r.day == 7))

    def test_false_suspension_detection(self):
        r = history("A21", 1)[0]
        withheld = replace(r, quality=r.stateless)
        self.assertEqual(analyze([withheld])["wrong_suspensions"], [r.ref])
        self.assertEqual(review([withheld])["urgent"][0]["priority"], "P0")
        self.assertFalse(review([withheld])["proposals"])

    def test_correct_refusal_cannot_be_reclassified(self):
        r = history("A29", 1)[0]
        self.assertEqual(symptoms(r), ["EXPECTED_REFUSAL"])
        self.assertEqual(review([r])["status"], "EXPECTED_REFUSAL")
        with self.assertRaises(AstraError):
            replace(r, intent="trace_execution")

    def test_clean_or_inconclusive_never_generates_edits(self):
        for k in ("A25", "A26", "A30"):
            r = review(history(k))
            self.assertFalse(r["proposals"])
            self.assertEqual(bool(r["next_check"]), k != "A30")

    def test_dossier_filter_and_markdown(self):
        doc = markdown(evaluate("proposals", "dev", dossier="A09"))
        self.assertIn("MEMORY_INTERFERENCE", doc)
        self.assertIn("Human review required", doc)
        self.assertTrue(doc.isascii())
        for args in (("evaluate", "A01"), ("causes", "A03")):
            with self.assertRaises(AstraError):
                evaluate(args[0], "dev", dossier=args[1])

    def test_only_reported_history_enters_proposals(self):
        with patch("astra.self_analysis.inputs", wraps=inputs) as generate:
            doc = evaluate("proposals", "dev", details=True, dossier="A01")
            self.assertEqual([c.args[1] for c in generate.call_args_list], [0, 1, 2])
        r = doc["results"][0]
        refs = {e["ref"] for e in r["history"]}
        for proposal in r["proposals"]:
            self.assertTrue(set(proposal["evidence"]) <= refs)

    def test_empty_denominators_do_not_pass(self):
        decision = (False, [], "HEALTHY")
        record = ("A30", {k: decision for k in ("count", "rules", "evidence")}, [])
        self.assertFalse(_grade([record])["meets_targets"])
        self.assertIsNone(tally([("A30", decision)])["recall"])

    def test_wrong_mechanism_is_not_recall_of_cause(self):
        r = tally([("A01", (True, ["ROUTING_ERROR"], "SUPPORTED"))])
        self.assertEqual((r["recall"], r["top_three_rate"]), (1, 0))
        with self.assertRaises(AstraError):
            tally([("A01", (True, [], "SUPPORTED"))]*2)

    def test_refusal_is_not_a_healthy_denominator(self):
        r = tally([("A29", (True, [], "ALERT"))])
        self.assertEqual((r["clean"], r["refusals"], r["false_refusals"]), (0, 1, 1))

    def test_no_activity_on_refusal(self):
        r = history("A29", 1)[0]
        for changes in (dict(calls=1), dict(revisions=1), dict(applied=True)):
            with self.assertRaises(AstraError):
                replace(r.hybrid, **changes)
