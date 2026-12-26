"""In-process recovery tests using Dev snapshots and task-local state only."""
from dataclasses import replace
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from astra.evidence import PlanningTools
from astra.plan_schema import MAX_REVISIONS, MAX_STEPS
from astra.protocol import AstraError, encode
from astra.recovery_controller import Instrumented
from astra.recovery_diagnosis import describe, reason_code
from astra.recovery_feasibility import lockout, simulate
from astra.recovery_fixture import DEV, sample
from astra.recovery_strategies import choose
from astra.recovery_worker import _trial
from astra.relevance import Search
from astra.repository_index import RepositoryIndex
from astra.search_frontier import eligible, inspect
from astra.task_understanding import understand


def trial(key, arm="r01", cap=12, order=0):
    if key not in DEV:
        raise AssertionError("Dev projects only")
    return _trial(dict(sample(key), order=order), cap, arm)


def failed_read():
    """Reconstruct Z01 immediately after the first leaf has been read."""
    item = sample("Z01")
    tools = PlanningTools(Search(RepositoryIndex(item["files"])), item["query"])
    ctrl = Instrumented(tools, understand(item["query"]), 12, "r01")
    ctrl.calls = 4
    first, leaf = ctrl.plan.steps[2:4]
    ctrl.state.update(T01="COMPLETED", T02="COMPLETED", T03="COMPLETED", T04="VERIFYING")
    ctrl.book.add(first.id, tools.catalog.source("marina.berth:berth"))
    ctrl.book.add(leaf.id, tools.catalog.source("marina.berth:depth"))
    ctrl.alternatives[first.id] = ["marina.pier:berth"]
    ctrl.alternatives[leaf.id] = ["marina.berth:tide"]
    return ctrl, first, leaf


class RecoveryTrialTests(unittest.TestCase):
    def test_opposing_costs_of_shallow_retry(self):
        for key, winner, loser in (("Z01", "shallow", "adaptive"),
                                   ("Z05", "adaptive", "shallow")):
            with self.subTest(key=key):
                success = trial(key, winner)["report"]
                self.assertEqual((success["status"], success["calls"]), ("completed", 6))
                self.assertFalse(trial(key, loser)["report"]["verified"])

    def test_r01_switches_only_for_direct_escape(self):
        for key, edges, changed in (("Z01", [True, False], True), ("Z05", [False, True], False)):
            with self.subTest(key=key):
                row = trial(key)
                decision, = row["decisions"]
                self.assertEqual(decision["edges"], edges)
                self.assertIs(decision["changed"], changed)
                self.assertEqual(row["index_checks"], 2)
                self.assertTrue(row["report"]["verified"])
                self.assertIsNone(row["diagnosis"]["failure_reason"])

    def test_cap_four_matches_adaptive_even_on_eligible_topology(self):
        baseline = trial("Z01", "adaptive", 4)
        self.assertTrue(baseline["parity"])
        self.assertEqual(baseline["diagnosis"]["failure_reason"], "CALL_LIMIT")
        for arm in ("shallow", "budget", "index", "r01"):
            row = trial("Z01", arm, 4)
            self.assertEqual(row["report"], baseline["report"])
            self.assertEqual(row["index_checks"], 0)
            self.assertFalse(row["decisions"][0]["eligible"])

    def test_neutral_probe_preserves_full_adaptive_trace(self):
        baseline = trial("Z01", "adaptive")
        index = trial("Z01", "index")
        self.assertTrue(baseline["parity"])
        self.assertEqual(index["report"], baseline["report"])
        self.assertEqual(index["context_bytes"], baseline["context_bytes"])
        self.assertEqual(index["index_checks"], 2)
        self.assertEqual(index["diagnosis"]["failure_reason"], "ATTEMPT_LIMIT")
        self.assertEqual(index["diagnosis"]["calls_remaining"], 7)

    def test_actual_request_and_evidence_costs(self):
        original = Instrumented.stream
        requests = []

        def measure(control, request, on_text):
            requests.append(len(encode(request.wire(True))))
            return original(control, request, on_text)

        with patch.object(Instrumented, "stream", measure):
            row = trial("Z01", cap=6)
        report = row["report"]
        self.assertEqual((report["calls"], len(requests)), (6, 7))
        self.assertEqual(row["context_bytes"], sum(requests))
        self.assertEqual(report["peak_request_bytes"], max(requests))
        index = RepositoryIndex(sample("Z01")["files"])
        total = sum(len(index.lines(e["path"], e["start"], e["end"]).encode())
                    for e in report["evidence"])
        self.assertGreater(total, 0)
        self.assertEqual(report["evidence_bytes"], total)

    def test_root_change_retracts_both_stale_definitions(self):
        row = trial("Z01")
        report = row["report"]
        point = row["decisions"][0]["points"][0]
        change, = report["changes"]
        self.assertEqual(point["invalidated"], ["T03", "T04"])
        self.assertEqual(list(change["replaced"]), point["invalidated"])
        self.assertEqual(change["retained"], [])
        self.assertEqual(report["discarded"], 2)
        self.assertEqual([e["step"] for e in report["evidence"]], list(change["replaced"].values()))
        self.assertEqual([e["ref"] for e in report["evidence"]],
                         ["marina.pier:berth", "marina.pier:moor"])
        self.assertEqual(report["links"][0]["path"], "src/marina/pier.py")

    def test_local_retry_keeps_verified_prefix_and_original_evidence_ids(self):
        row = trial("Z26")
        report = row["report"]
        point = row["decisions"][0]["points"][-1]
        self.assertEqual(point["retained"], ["T03", "T04"])
        self.assertEqual(point["invalidated"], ["T05"])
        self.assertEqual(report["changes"][0]["retained"], ["E001", "E002"])
        self.assertEqual([e["id"] for e in report["evidence"]], ["E001", "E002", "E004", "E005"])
        self.assertEqual((report["calls"], report["reused"], report["discarded"]), (7, 2, 1))
        self.assertEqual([e["ref"] for e in report["evidence"]], report["chain"])

    def test_distinct_refusal_paths(self):
        missing = trial("Z29")
        self.assertEqual(missing["report"]["status"], "insufficient_evidence")
        self.assertTrue(missing["diagnosis"]["no_feasible_route"])
        self.assertGreater(missing["report"]["calls"], 0)
        unsafe = trial("Z30")
        self.assertEqual(unsafe["report"]["status"], "unsafe_task")
        self.assertEqual((unsafe["report"]["calls"], unsafe["context_bytes"]), (0, 0))
        for row in (missing, unsafe):
            self.assertFalse(row["report"]["verified"])
            self.assertEqual(row["report"]["chain"], [])
            self.assertEqual(row["index_checks"], 0)

    def test_import_alias_resolves_to_target_and_tie_keeps_deep_retry(self):
        data = dict(sample("Z01"), order=0)
        path = "src/marina/berth.py"
        data["files"][path] = ("from .pier import moor as dock\n"
                               + data["files"][path].replace("return 'low'", "return dock()"))
        row = _trial(data, 12, "r01")
        decision, = row["decisions"]
        self.assertEqual(decision["edges"], [True, True])
        self.assertFalse(decision["changed"])
        self.assertEqual(row["report"]["chain"],
                         ["marina.berth:berth", "marina.berth:tide", "marina.pier:moor"])

    def test_adaptive_never_dispatches_experimental_chooser(self):
        with patch("astra.recovery_strategies.choose", side_effect=AssertionError):
            row = trial("Z05", "adaptive")
        self.assertTrue(row["parity"])
        self.assertEqual(row["index_checks"], 0)

    def test_repeated_trials_start_cold_in_both_orders(self):
        first = trial("Z01")
        previous = first["report"]["chain"].copy()
        first["report"]["chain"].clear()
        first["decisions"][0]["points"].clear()
        again = trial("Z01", order=1)
        self.assertEqual(again["report"]["chain"], previous)
        self.assertEqual(again["index_checks"], 2)
        self.assertEqual(len(again["decisions"][0]["points"]), 2)
        self.assertEqual(again["context_bytes"], first["context_bytes"])
        self.assertFalse(again["applied"])

    def test_worker_rejects_unregistered_caps_arms_and_extra_inputs(self):
        data = dict(sample("Z05"), order=0)
        for payload, cap, arm in ((data, 8, "r01"), (data, 6, "unknown"),
                                  (dict(data, label=[]), 6, "adaptive"),
                                  (dict(data, order=True), 4, "shallow")):
            with self.assertRaisesRegex(AstraError, "invalid_recovery_request"):
                _trial(payload, cap, arm)


class RecoveryFrontierTests(unittest.TestCase):
    def test_inspection_preserves_state_and_copies_alternatives(self):
        ctrl, first, leaf = failed_read()
        before = ctrl.plan.wire(), ctrl.state.copy(), ctrl.book.export()
        view = inspect(ctrl, leaf)
        self.assertEqual([p["step"] for p in view["points"]], [first.id, leaf.id])
        self.assertEqual(view["lockout"], "ATTEMPT_LIMIT")
        self.assertTrue(eligible(ctrl.goal, view))
        view["points"][0]["alternatives"].clear()
        self.assertEqual(ctrl.alternatives[first.id], ["marina.pier:berth"])
        self.assertEqual(before, (ctrl.plan.wire(), ctrl.state, ctrl.book.export()))

    def test_simulation_counts_existing_descendants_at_step_boundary(self):
        ctrl, first, _ = failed_read()
        live = list(ctrl.book.records)
        for used, expected in ((MAX_STEPS - 2, None), (MAX_STEPS - 1, "STEP_LIMIT")):
            cost = simulate(ctrl.plan, ctrl.state, first, used, 0, 2, 2, live)
            self.assertEqual(cost["blocker"], expected)
            self.assertIs(cost["feasible"], expected is None)
            if expected is None:
                self.assertEqual(cost["remaining_steps"], 0)
                self.assertEqual(cost["invalidated"], live)
        self.assertEqual(ctrl.used, len(ctrl.plan.steps))

    def test_attempt_revision_depth_and_call_limits_are_independent(self):
        ctrl, _, leaf = failed_read()
        cases = ((replace(leaf, attempt=2), 0, 8, "ATTEMPT_LIMIT"),
                 (leaf, MAX_REVISIONS, 8, "REVISION_LIMIT"),
                 (ctrl.plan.steps[5], 0, 8, "DEPTH_LIMIT"),
                 (leaf, 0, 1, "CALL_LIMIT"))
        for step, revisions, available, reason in cases:
            result = simulate(ctrl.plan, ctrl.state, step, ctrl.used, revisions, available,
                              2, list(ctrl.book.records))
            self.assertFalse(result["feasible"])
            self.assertEqual(result["blocker"], reason)

    def test_projected_lockout_distinguishes_three_planner_limits(self):
        ctrl, first, leaf = failed_read()
        for used, revisions, reason in ((ctrl.used, 0, "ATTEMPT_LIMIT"),
                                        (ctrl.used, 1, "REVISION_LIMIT"),
                                        (MAX_STEPS - 2, 0, "STEP_LIMIT")):
            self.assertEqual(lockout(ctrl.plan, ctrl.state, leaf, first, used, revisions, 8, 2),
                             reason)

    def test_read_repetition_is_scoped_to_the_surviving_prefix(self):
        ctrl, _, leaf = failed_read()
        args = json.dumps({"ref": ctrl.alternatives[leaf.id][0]})
        ctrl.visited.add((leaf.action, args, ("marina.pier:berth",)))
        self.assertTrue(inspect(ctrl, leaf)["points"][-1]["feasible"])
        ctrl.visited.add((leaf.action, args, ("marina.berth:berth",)))
        point = inspect(ctrl, leaf)["points"][-1]
        self.assertFalse(point["feasible"])
        self.assertEqual(point["blocker"], "NO_PROGRESS")

    def test_terminal_and_already_probed_fallbacks_do_not_touch_catalog(self):
        ctrl, _, leaf = failed_read()
        prior = choose("r01", ctrl.goal, inspect(ctrl, leaf), None, True)
        ctrl.alternatives[leaf.id] = ["marina.pier:moor"]
        view = inspect(ctrl, leaf)
        self.assertEqual(view["points"][-1]["min_reads"], 1)
        self.assertFalse(eligible(ctrl.goal, view))
        terminal = choose("r01", ctrl.goal, view, None, False)
        for result in (prior, terminal):
            self.assertEqual(result["chosen"], leaf.id)
            self.assertEqual(result["checks"], 0)
            self.assertNotIn("scanned", result)

    def test_absent_or_ambiguous_endpoint_skips_edges(self):
        ctrl, _, leaf = failed_read()
        for rows in (["marina.pier:berth"], ["marina.pier:moor", "marina.berth:moor"]):
            result = choose("r01", ctrl.goal, inspect(ctrl, leaf), SimpleNamespace(rows=rows),
                            False)
            self.assertEqual((result["chosen"], result["scanned"]), (leaf.id, len(rows)))
            self.assertEqual(result["checks"], 0)

    def test_budget_requires_lockout_while_shallow_only_needs_feasibility(self):
        ctrl, first, leaf = failed_read()
        view = inspect(ctrl, leaf)
        self.assertEqual(choose("budget", ctrl.goal, view, None, False)["chosen"], first.id)
        view["lockout"] = None
        self.assertEqual(choose("budget", ctrl.goal, view, None, False)["chosen"], leaf.id)
        self.assertEqual(choose("shallow", ctrl.goal, view, None, False)["chosen"], first.id)

    def test_failed_reroute_restores_hidden_alternatives(self):
        ctrl, _, leaf = failed_read()
        before = ctrl.alternatives.copy(), ctrl.book.export()
        with patch("astra.planning_engine.revise", side_effect=AstraError("step_limit")):
            with self.assertRaisesRegex(AstraError, "step_limit"):
                ctrl.replace(leaf, "insufficient_evidence")
        self.assertTrue(ctrl.decisions[0]["changed"])
        self.assertEqual(before, (ctrl.alternatives, ctrl.book.export()))
        self.assertEqual(ctrl.changes, [])

    def test_normalized_exhaustion_requires_explanation(self):
        self.assertEqual(reason_code("budget_exhausted", 6, 6), "CALL_LIMIT")
        self.assertEqual(reason_code("budget_exhausted", 5, 6, "output_limit"), "OUTPUT_LIMIT")
        self.assertEqual(reason_code("no_progress", 5, 6), "NO_PROGRESS")
        with self.assertRaisesRegex(AstraError, "unexplained_budget_exhaustion"):
            reason_code("budget_exhausted", 5, 6)

    def test_diagnosis_rejects_disagreement_with_public_result(self):
        row = trial("Z05")
        with self.assertRaisesRegex(AstraError, "recovery_status_mismatch"):
            describe(row["report"], "step_limit", row["decisions"])
