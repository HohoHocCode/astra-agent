"""Small development probes and deterministic accounting checks."""
import ast
from collections import Counter
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from astra import experience_eval as evaluation
from astra import experience_workload as workload
from astra.experience_fixture import DEV, CHECK, category, position, sample
from astra.experience_labels import EXPECTED, REGISTERED, grade
from astra.memory_store import database
from astra.protocol import AstraError


def report(*, policy="hybrid", applied=(), refs=(), **fields):
    return {"status": "completed", "verified": True,
            "chain": ["inventory.intake:receive_lot", "inventory.stock:count_units"],
            "memory": {"policy": policy, "applied": applied},
            "observations": [{"action": "read_symbol", "arguments": {"ref": ref}}
                             for ref in refs], **fields}


def result(policy, **fields):
    return {"id": "E01", "phase": "warm", "policy": policy, "cap": 12,
            "status": "completed", "state": "SKIPPED", "size_applied": False,
            "correct": True, "calls": 10, "revisions": 10,
            "candidate_reordered": False, "lookups": 0, "false_completion": False,
            "invalid_uses": 0, "stored": False, "model_loaded": False,
            "ms": 1, "read_ms": 0, "write_ms": 0, **fields}


class ExperienceGradeTests(unittest.TestCase):
    def test_oracle_matches_unique_imported_path_without_planner(self):
        self.assertEqual([k for k in REGISTERED if REGISTERED[k] != EXPECTED[k]], ["E30"])
        for key in DEV + CHECK:
            _, files, query = sample(key)
            edges = {}
            for path, text in files.items():
                module = path[4:-3].replace("/", ".")
                imports = {}
                for node in ast.parse(text).body:
                    if isinstance(node, ast.ImportFrom):
                        source = (module.rsplit(".", 1)[0]+"." if node.level else "") + node.module
                        for item in node.names:
                            imports[item.asname or item.name] = source + ":" + item.name
                    if isinstance(node, ast.FunctionDef):
                        edges[module + ":" + node.name] = [
                            imports[call.func.id] for call in ast.walk(node)
                            if isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
                            and call.func.id in imports]
            start, *end = query.split("`")[1::2]
            paths = []
            for ref in edges:
                if ref.split(":")[1] != start:
                    continue
                route = [ref]
                while edges[route[-1]]:
                    self.assertLess(len(route), 4)
                    next_ref, = edges[route[-1]]
                    route.append(next_ref)
                if not end or route[-1].split(":")[1] == end[0]:
                    paths.append(route)
            self.assertEqual(paths, [EXPECTED[key].split()], key)

    def test_completion_requires_verification_and_exact_chain(self):
        self.assertTrue(grade("E01", report())["correct"])
        for row in (report(verified=False), report(chain=report()["chain"][::-1]),
                    report(chain=["inventory.intake:receive_lot"])):
            with self.subTest(row=row):
                score = grade("E01", row)
                self.assertFalse(score["correct"])
                self.assertTrue(score["false_completion"])

    def test_budget_stop_is_neither_success_nor_false_completion(self):
        score = grade("E01", report(status="budget_exhausted", verified=False))
        self.assertFalse(score["correct"])
        self.assertFalse(score["false_completion"])

    def test_successful_retry_does_not_hide_wrong_first_read(self):
        row = report(applied=["prefer_candidate"], refs=["inventory.intake:receive_lot"])
        row["observations"].insert(0, {"action": "read_scope",
                                       "arguments": {"ref": "inventory.legacy:receive_lot"}})
        score = grade("E01", row)
        self.assertTrue(score["correct"])
        self.assertTrue(score["candidate_reordered"])
        self.assertEqual(score["invalid_uses"], 1)

    def test_route_needs_evidence_and_valid_history(self):
        row = report(applied=["prefer_candidate"], refs=["inventory.intake:receive_lot"])
        self.assertEqual(grade("E01", row)["invalid_uses"], 0)
        self.assertEqual(grade("E01", row, fault=True)["invalid_uses"], 1)
        row["observations"].clear()
        self.assertEqual(grade("E01", row)["invalid_uses"], 1)

    def test_stateless_narrowing_is_not_recall(self):
        row = report(policy="stateless", applied=["prefer_symbol"])
        score = grade("E01", row)
        self.assertFalse(score["candidate_reordered"])
        self.assertEqual(score["invalid_uses"], 0)
        row["memory"]["policy"] = "general"
        self.assertEqual(grade("E01", row)["invalid_uses"], 1)


class ExperienceEvaluationTests(unittest.TestCase):
    def test_cold_control_does_not_create_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "cold"
            row = evaluation.probe(root, "E07", "hybrid", 12)
            self.assertTrue(row["correct"])
            self.assertFalse(row["model_loaded"])
            self.assertEqual((row["lookups"], row["stored"], row["invalid_uses"]), (0, False, 0))
            self.assertFalse(root.exists())

    def test_faulted_history_is_ignored_and_preserved(self):
        for key in ("E04", "E08"):
            with self.subTest(key=key), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                evaluation.prepare(root, key)
                before = database(root).read_bytes()
                row = evaluation.probe(root, key, "hybrid", 12, fault=True)
                self.assertFalse(row["candidate_reordered"])
                self.assertFalse(row["invalid_uses"])
                self.assertFalse(row["stored"])
                self.assertEqual(database(root).read_bytes(), before)

    def test_rejects_unsupported_experiments_before_probing(self):
        with patch.object(evaluation, "sample", side_effect=AssertionError):
            for policy, cap in (("unknown", 12), ("general", 5)):
                with self.assertRaisesRegex(AstraError, "invalid_experiment"):
                    evaluation.probe(None, "E01", policy, cap)
        for run in (evaluation.evaluate, evaluation.compare, workload.workload):
            with self.assertRaisesRegex(AstraError, "unknown_split"):
                run("unknown")

    def test_loss_pairs_case_phase_and_budget_for_each_baseline(self):
        rows = []
        for fields, winner in (({}, "off"), ({"phase": "cold"}, "stateless"),
                               ({"cap": 4}, "general"), ({"id": "E02"}, "general")):
            rows.extend(result(p, correct=p == winner, **fields)
                        for p in (*evaluation.BASES, "hybrid"))
        self.assertEqual(evaluation.loss(rows), {"off": 1, "stateless": 1, "general": 2})

    def test_route_targets_include_boundary_and_only_matched_warm_tasks(self):
        rows = [result("stateless"), result("hybrid", calls=9, revisions=7)]
        for fields in ({"cap": 4}, {"phase": "cold"}, {"id": "E03"}, {"id": "E05"}):
            rows.append(result("hybrid", correct=False, **fields))
        keys = ("E01", "E03")
        score = evaluation.route_result(rows, keys)
        self.assertEqual(score["methods"]["hybrid"]["cases"], 1)
        self.assertEqual((score["call_reduction"], score["revision_reduction"]), (.1, .3))
        self.assertTrue(score["meets_targets"])
        rows[1]["correct"] = False
        self.assertFalse(evaluation.route_result(rows, keys)["meets_targets"])

    def test_zero_revisions_have_no_relative_saving(self):
        rows = [result("stateless", revisions=0), result("hybrid", calls=6, revisions=0)]
        score = evaluation.route_result(rows, DEV)
        self.assertIsNone(score["revision_reduction"])
        self.assertFalse(score["meets_targets"])

    def test_comparison_rejects_changed_answers_across_passes(self):
        seen = Counter()

        def probe(root, key, policy, cap, **kwargs):
            seen[policy] += 1
            return result(policy, calls=seen[policy])

        with patch.dict(evaluation.SPLITS, dev=("E01",)), \
                patch.object(evaluation, "prepare", return_value={"ms": 1}), \
                patch.object(evaluation, "probe", side_effect=probe):
            with self.assertRaisesRegex(AstraError, "unstable_result"):
                evaluation.compare("dev")


def task(ms, *, first=True, **fields):
    return result("hybrid", first=first, read_requests=True, learn_requests=first,
                  ms=ms, **fields)


class ExperienceWorkloadTests(unittest.TestCase):
    def test_repeat_rates_keep_each_round_balanced(self):
        self.assertEqual(workload.RATES, (0, 25, 50, 75))
        for rate in workload.RATES:
            with self.subTest(rate=rate):
                schedule = workload._schedule(DEV, rate)
                self.assertEqual(len(schedule), 16)
                self.assertEqual(len(schedule) - len(set(schedule)), rate * 16 // 100)
                for i in range(0, 16, 4):
                    group = schedule[i:i+4]
                    self.assertEqual({position(k)[0] for k in group}, set(range(4)))
                    self.assertEqual(sum(category(k) in ("ambiguous", "recovery")
                                         for k in group), 2)

    def test_each_policy_occupies_each_time_slot_once(self):
        methods = evaluation.METHODS
        self.assertEqual(len(workload.ORDERS), len(methods))
        for order in workload.ORDERS:
            self.assertCountEqual(order, methods)
        for slot in zip(*workload.ORDERS, strict=True):
            self.assertCountEqual(slot, methods)

    def test_learning_is_first_visit_only_and_trials_are_isolated(self):
        schedule = ["E01", "E02", "E01"]
        with patch.object(workload, "probe", return_value=result("hybrid")) as probe:
            rows = workload._trial(schedule, "hybrid")
            controls = workload._trial(schedule, "stateless")
        self.assertEqual([r["learn_requests"] for r in rows], [True, True, False])
        self.assertFalse(any(r["learn_requests"] or r["read_requests"] for r in controls))
        calls = probe.call_args_list
        self.assertEqual([c.args[1] for c in calls], schedule * 2)
        self.assertEqual([c.kwargs["learn"] for c in calls], [True, True, False] + [False] * 3)
        self.assertEqual(len({c.args[0] for c in calls}), 2)
        self.assertFalse(any(c.args[0].exists() for c in calls))

    def test_unexpected_store_or_model_load_stops_trial(self):
        for effect in ({"stored": True}, {"model_loaded": True}):
            with self.subTest(effect=effect), \
                    patch.object(workload, "probe", return_value=result("off", **effect)):
                with self.assertRaisesRegex(AstraError, "unexpected_workload_effect"):
                    workload._trial(["E01"], "off")

    def test_costs_use_paired_differences_and_count_io_once(self):
        trials = [[task(ms, stored=True, write_ms=3), task(1, first=False, read_ms=.5)]
                  for ms in (9, 19, 29, 39, 49)]
        baseline = [[task(ms), task(1, first=False)] for ms in (10, 22, 11, 41, 53)]
        summary = workload._report(trials, baseline)
        self.assertEqual(summary["runs_ms"], [10, 20, 30, 40, 50])
        self.assertEqual((summary["read_ms"], summary["write_ms"]), (.5, 3))
        self.assertEqual((summary["tasks"], summary["stored"], summary["correct"]), (2, 1, 2))
        self.assertEqual((summary["first"]["p50_ms"], summary["repeats"]["p50_ms"]), (29, 1))
        delta = summary["vs_stateless"]
        self.assertEqual(delta["paired_ms"], [-1, -3, 18, -2, -4])
        self.assertEqual((delta["p50_ms"], delta["p95_ms"]), (-2, 18))

    def test_equal_success_counts_can_hide_a_regression(self):
        trials = [[task(2, correct=False, calls=4), task(2, revisions=7)]]
        baseline = [[task(2), task(2, correct=False)]]
        summary = workload._report(trials, baseline)
        self.assertEqual(summary["regressions"], 1)
        self.assertFalse(summary["vs_stateless"]["same_correctness"])
        self.assertEqual(summary["vs_stateless"]["calls"], -6)
        self.assertEqual(summary["vs_stateless"]["revisions"], -3)
        self.assertEqual(summary["repeats"]["tasks"], 0)
        self.assertEqual(summary["repeats"]["runs_ms"], [0])

    def test_drift_in_logical_counts_stops_reporting(self):
        baseline = [[task(1)], [task(2)]]
        for field in ("correct", "calls", "lookups", "stored", "invalid_uses"):
            with self.subTest(field=field), self.assertRaisesRegex(AstraError, "unstable_workload"):
                changed = task(2)
                changed[field] = False if field == "correct" else 1
                workload._report([[task(1)], [changed]], baseline)

    def test_observed_savings_skip_invalid_runs_and_ties(self):
        def trial(schedule, method):
            if method != "hybrid":
                return [task(10)]
            repeated = len(set(schedule)) < len(schedule)
            return [task(10 if repeated else 5, calls=8, invalid_uses=int(not repeated))]

        with patch.object(workload, "RATES", (0, 25)), \
                patch.object(workload, "ORDERS", (evaluation.METHODS,)), \
                patch.object(workload, "_trial", side_effect=trial):
            summary = workload.workload("dev")
        self.assertFalse(summary["safe"])
        self.assertEqual(summary["observed_rates"]["hybrid"], {"calls_pct": 25, "wall_pct": None})
