"""Registration, gates and post-hoc metrics on local controls only."""
from dataclasses import replace
import unittest

from astra.context_benchmark import FROZEN, compare_one, decision, paired, study
from astra.context_builder_v2 import DEFAULT_OPTION
from astra.context_cases import Case, dataset
from astra.context_diagnostics import baseline_trace, classify, grade, oracle, percentile, summarize
from astra.protocol import AstraError
from astra.repo_evidence import packet
from astra.repo_samples import fixture
from astra.retrieval_router import Router


def run_rows(n=16, ok=6, bpe=1000, p95=10):
    return dict(n=n, complete=ok, matched=ok * 2, duplicate=0, fits=n, bpe=bpe, p95_ms=p95,
                gains=[], losses=[])


class StudyDecisionTests(unittest.TestCase):
    def test_confirmation_constraints_precede_source_access(self):
        self.assertEqual(FROZEN, "no-intent")
        self.assertEqual(DEFAULT_OPTION, FROZEN)
        for kwargs in (dict(controls=True, counter=len), dict(counter=None)):
            with self.assertRaisesRegex(AstraError, "confirmation_locked"):
                study("check", lambda: None, **kwargs)

    def test_development_two_gains(self):
        base = run_rows()
        candidate = dict(run_rows(ok=8), gains=["a", "b"])
        self.assertEqual(decision({"C0": base, "C1": candidate}, "dev")["dev_selection"], "C1")

    def test_reject_dev_loss(self):
        row = dict(run_rows(ok=8), gains=["a", "b", "c"], losses=["d"])
        self.assertIsNone(decision({"C0": run_rows(), "C1": row}, "dev")["dev_selection"])

    def test_measured_counts_required(self):
        row = dict(run_rows(ok=8, bpe=None), gains=["a", "b"])
        self.assertIsNone(decision({"C0": run_rows(), "C1": row}, "dev")["dev_selection"])

    def test_break_tie_by_simplicity(self):
        row = dict(run_rows(ok=8), gains=["a", "b"])
        result = decision({"C0": run_rows(), "C4": row, "C2": row}, "dev")
        self.assertEqual(result["dev_selection"], "C2")

    def test_under_budget_preferred(self):
        row = dict(run_rows(ok=8), gains=["a", "b"])
        other = dict(run_rows(ok=9, bpe=1300), gains=["a", "b", "c"])
        picked = decision({"C0": run_rows(), "C4": row, "C2": other}, "dev")
        self.assertEqual(picked["dev_selection"], "C4")

    def test_quality_and_target_are_distinct(self):
        row = dict(run_rows(24, 10, 1100, 60), gains=list("abcd"))
        result = decision({"C0": run_rows(24), "C4": row}, "check")
        self.assertTrue(result["gates"]["C4"]["quality_gate"])
        self.assertFalse(result["gates"]["C4"]["target_65"])
        self.assertFalse(result["adopted"])

    def test_reject_growth_or_loss(self):
        candidate = dict(run_rows(24, 10), gains=list("abcd"))
        for key, bad in (("bpe", 1101), ("p95_ms", 60.01), ("losses", ["lost"]),
                         ("fits", 23), ("duplicate", 1)):
            data = {"C0": run_rows(24), "C3": dict(candidate, **{key: bad})}
            self.assertFalse(decision(data, "check")["gates"]["C3"]["quality_gate"])

    def test_efficiency_requires_the_same_successes(self):
        a, b = run_rows(24), run_rows(24, bpe=800)
        self.assertTrue(decision({"C0": a, "C1": b}, "check")["gates"]["C1"]["efficiency_only"])
        b.update(gains=["new"], losses=["old"])
        self.assertFalse(decision({"C0": a, "C1": b}, "check")["gates"]["C1"]["efficiency_only"])

    def test_require_complete_denominator(self):
        with self.assertRaisesRegex(AstraError, "incomplete_study"):
            decision({"C0": run_rows()}, "check")

    def test_nearest_rank(self):
        self.assertEqual(percentile([1, 4, 2, 3], 50), 2)
        self.assertEqual(percentile(list(range(1, 25))), 23)


class ContextMetricsTests(unittest.TestCase):
    def setUp(self):
        self.project = fixture()
        path = "src/orchard/intake.py"
        self.case = Case("x", "caller", "Who calls validate_pear?",
                         ((path, 4, "validate_pear"),), ((path, 3, 4),))
        self.router = Router(self.project.index, self.case.query)
        self.rank = self.router.select("bm25")

    def test_local_registration(self):
        src, cases = dataset("synthetic", "dev")
        self.assertEqual(len(cases), 24)
        self.assertEqual(len({case.required for case in cases}), 24)
        self.assertTrue(src.index.size > 8192)

    def test_only_public_inputs_have_confirmation(self):
        with self.assertRaisesRegex(AstraError, "unknown_split"):
            dataset("synthetic", "check")

    def test_nonoverlap_and_anchor_text(self):
        p = self.case.ranges[0][0]
        self.case.validate(self.project.index)
        for other in (replace(self.case, ranges=((p, 3, 4), (p, 4, 4))),
                      replace(self.case, ranges=((p, 1, 2),)),
                      replace(self.case, anchors=((p, 4, "not present"),)),
                      replace(self.case, anchors=self.case.anchors * 2)):
            with self.assertRaises(AstraError):
                other.validate(self.project.index)

    def test_hard_rank_limit(self):
        rank = replace(self.rank, hits=())
        bounds = oracle(self.project, self.case, self.router, rank)
        self.assertFalse(bounds["eligible"])
        self.assertFalse(bounds["witness"])

    def test_empty_evidence_cannot_be_complete(self):
        q = "unknownthinghere"
        router = Router(self.project.index, q)
        rank = router.select("bm25")
        case = replace(self.case, query=q)
        out = packet(self.project, router, "bm25")
        trace = baseline_trace(self.project.index, q, rank.hits, out["context"])
        bounds = oracle(self.project, case, router, rank)
        row = grade(self.project, case, rank, out, trace, bounds)
        self.assertEqual(row["failures"], {"F1": 1})
        self.assertFalse(row["complete"])

    def test_fitting_witness(self):
        bound = oracle(self.project, self.case, self.router, self.rank)
        self.assertTrue(bound["witness"])
        self.assertTrue(bound["eligible"])

    def test_reason_codes(self):
        path, n = self.case.anchors[0][:2]
        key = (path, n)
        trace = dict(ranked=set(), offered=set(), budget=set())
        for reason, field, value in (("F1", "ranked", path), ("F2", "offered", key),
                                     ("F3", "budget", key)):
            self.assertEqual(classify(self.case, set(), trace, True), {reason: 1})
            trace[field].add(value)
        self.assertEqual(classify(self.case, set(), trace, False), {"F4": 1, "F7": 1})

    def test_no_precision_from_unknown_labels(self):
        rows = compare_one(self.project, self.case, "bm25", ("C0", "C1"), lambda: None)
        report = summarize([rows["C0"]])
        self.assertLess(report["precision_proxy"], 1)
        self.assertEqual(report["complete"], 1)
        self.assertEqual(report["duplicate"], 0)

    def test_repeatable_lengths_and_costs(self):
        texts = {}
        rows = compare_one(self.project, self.case, "bm25", ("C0", "C3"), lambda: None,
                           lambda s: len(s.encode()), texts)
        for name, row in rows.items():
            self.assertEqual(len(row["elapsed_ns"]), 3)
            self.assertEqual(row["packet_bytes"], row["bpe"])
            self.assertNotIn('"anchors"', texts["bm25." + name + ".x"])

    def test_mismatched_pairs_and_unregistered_arms(self):
        with self.assertRaisesRegex(AstraError, "unpaired_trials"):
            paired([dict(key="a")], [dict(key="b")])
        for arm, methods in (("repowise", ("C0",)), ("graph", ("C2",)),
                             ("bm25", ("C0", "C0"))):
            with self.assertRaisesRegex(AstraError, "unpaired_trials"):
                compare_one(self.project, self.case, arm, methods, lambda: None)

    def test_scorer_labels_do_not_enter_packet(self):
        x, y = {}, {}
        other = replace(self.case, key="changed", group="definition",
                        anchors=(("src/dock/intake.py", 4, "validate_pallet"),),
                        ranges=(("src/dock/intake.py", 3, 4),))
        for case, table in ((self.case, x), (other, y)):
            compare_one(self.project, case, "bm25", ("C0", "C4"), lambda: None, samples=table)
        self.assertEqual(list(x.values()), list(y.values()))

    def test_interrupt_before_query(self):
        def abort():
            raise AstraError("memory_pressure")
        with self.assertRaisesRegex(AstraError, "memory_pressure"):
            compare_one(self.project, self.case, "bm25", ("C0",), abort)
