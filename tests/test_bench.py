from dataclasses import replace
import unittest
from unittest.mock import patch

from astra.agent import ContextStats, Observation, Run
from astra.bench import Action, READ_TASKS, TASKS, evaluate, make_case, run_bench
from astra.protocol import AstraError


def example(case):
    events = tuple(Observation(i, action.name, action.status)
                   for i, action in enumerate(case.actions, 1))
    return Run(case.expected, len(events) + 1, 24, 8, events, ContextStats(100, 80, 50, 0))


class SmokeTests(unittest.TestCase):
    def test_end_to_end_registered_suite(self):
        from astra.recovery_evaluation import run
        from astra.recovery_fixture import DEV
        from astra.recovery_transfer_fixture import DEV as transfer_dev
        from astra.recovery_transfer_runner import run as transfer_run

        with (patch("astra.recovery_cases.run", wraps=run) as measured,
              patch("astra.recovery_transfer_cases.run", wraps=transfer_run) as study):
            report = run_bench()
        measured.assert_called_once_with(DEV)
        study.assert_called_once_with(transfer_dev)
        failures = [(t["id"], t.get("error")) for t in report["tasks"] if not t["passed"]]
        self.assertEqual((report["passed"], report["attempted"]), (430, 430), failures)
        self.assertIsNone(report["model_score"])
        self.assertFalse(report["model_loaded"])
        self.assertEqual([t["id"] for t in report["tasks"]], list(TASKS))
        self.assertEqual(report["tasks"][4]["statuses"], ["line_range", "ok", "ok"])
        self.assertEqual(report["tasks"][5]["statuses"], ["ok", "permission_denied", "ok"])
        self.assertEqual(list(TASKS), [f"S{i:02}" for i in range(1, 431)])
        tasks = report["tasks"]
        self.assertTrue(all(0 < t["peak_request_bytes"] <= 65536 for t in tasks[:11]))
        self.assertEqual([t["passed"] for t in tasks[6]["tests"]], [2, 4])
        self.assertTrue(tasks[7]["tests"][1]["restored"])
        self.assertTrue(all(t["fixture_removed"] for t in tasks[6:11]))
        self.assertTrue(all(t["calls"] == 0 and t["peak_request_bytes"] is None
                            and t["cleanup_verified"] for t in tasks[11:15]))
        self.assertEqual([t["statuses"][0] for t in tasks[11:15]],
                         ["completed", "preflight_blocked", "foreign_listener", "thermal_limit"])
        self.assertTrue(all(t["kind"] == "runtime" and t["cleanup_verified"]
                            and t["remaining_workers"] == 0 for t in tasks[15:25]))
        self.assertTrue(tasks[15]["second_worker_refused"])
        self.assertTrue(tasks[17]["json_sse_match"] and tasks[17]["fixture_round_trip"])
        self.assertEqual((tasks[18]["calls"], tasks[19]["calls"]), (4, 6))
        self.assertEqual([s["passed"] for s in tasks[19]["tests"]], [2, 4])
        self.assertEqual(tasks[20]["statuses"], ["startup_timeout"])
        self.assertEqual((tasks[21]["cycles"], tasks[21]["restarts"]), (2, 1))
        self.assertEqual((tasks[22]["statuses"], tasks[22]["calls"]), (["missing_done"], 0))
        self.assertEqual((tasks[23]["statuses"], tasks[23]["rollbacks"]), (["cancelled"], 1))
        self.assertEqual(tasks[24]["cycles"], 10)
        self.assertTrue(all(t["kind"] == "multi" and t["fixture_removed"] for t in tasks[25:40]))
        self.assertEqual([len(t["files_written"]) for t in tasks[31:33]], [2, 3])
        self.assertEqual([t["outcome"] for t in tasks[33:38]], [
            "incomplete_changes", "restored", "write_failure_restored", "stale_rejected",
            "worker_exit_restored"])
        self.assertEqual((tasks[38]["attempts"], tasks[38]["rollbacks"]), (2, 1))
        self.assertEqual((tasks[39]["calls"], tasks[39]["outcome"]), (18, "verified"))
        self.assertLessEqual(tasks[39]["peak_request_bytes"], 65536)
        self.assertEqual([r["outcome"] for r in tasks[40:55]], [
            "ready", "inventory_checked", "byte_identical", "manifest_mismatch",
            "inventory_mismatch", "unsupported_schema", "clean_restore", "destination_exists",
            "local_probes", "git_degraded", "interruption_detected", "reverse_restore",
            "recovery_blocked", "idempotent", "standalone_restore"])
        self.assertEqual(tasks[53]["repeat_writes"], 0)
        self.assertIn("agent", tasks[54]["probes"])
        self.assertTrue(all(r["kind"] == "retrieval" and not r["files_written"] for r in tasks[55:75]))
        self.assertEqual([r["included"] for r in tasks[67:70]], [1, 3, 5])
        self.assertEqual(tasks[74]["calls"], 4)
        self.assertLessEqual(tasks[74]["peak_request_bytes"], 65536)
        self.assertTrue(all(t["kind"] == "planning" and not t["files_written"] for t in tasks[75:100]))
        self.assertEqual((tasks[99]["revisions"], tasks[99]["reused"]), (1, 3))
        self.assertLessEqual(tasks[99]["peak_request_bytes"], 65536)
        self.assertTrue(all(t["kind"] == "memory" and not t["private_store"] for t in tasks[100:125]))
        self.assertEqual((tasks[124]["before"], tasks[124]["calls"]), (6, 4))
        self.assertLessEqual(tasks[124]["peak_request_bytes"], 65536)
        self.assertTrue(all(t["kind"] == "experience" and not t["private_store"] for t in tasks[125:150]))
        self.assertTrue(tasks[133]["size_applied"] and tasks[133]["candidate_reordered"])
        self.assertEqual((tasks[135]["lookups"], tasks[136]["lookups"]), (0, 0))
        self.assertEqual((tasks[149]["before"], tasks[149]["calls"]), (6, 4))
        self.assertLessEqual(tasks[149]["peak_request_bytes"], 65536)
        self.assertTrue(all(t["kind"] == "storage" and not t["private_store"]
                            and t["cleanup_verified"] for t in tasks[150:180]))
        self.assertEqual((tasks[169]["all_writes"], tasks[169]["selective_writes"]), (8, 4))
        self.assertEqual((tasks[179]["before"], tasks[179]["connection_opens"]), (14, 1))
        self.assertEqual(tasks[179]["correct"], 16)
        self.assertTrue(all(t["kind"] == "lifecycle" and not t["private_store"]
                            and t["cleanup_verified"] for t in tasks[180:210]))
        self.assertEqual(tasks[185]["verdict"], "HARMFUL")
        self.assertFalse(tasks[202]["old_applied"])
        self.assertEqual(tasks[209]["recommendation"], "REVALIDATE")
        self.assertTrue(all(t["kind"] == "analysis" and t["cleanup_verified"]
                            and not t["private_store"] and not t["automatic_changes"] for t in tasks[210:245]))
        self.assertEqual(tasks[218]["decision"], "EXPECTED_REFUSAL")
        self.assertEqual(tasks[233]["proposals"], 0)
        self.assertEqual(tasks[244]["proposals"], 2)
        sandbox = tasks[245:285]
        self.assertTrue(all(t["kind"] == "sandbox" and t["cleanup_verified"]
                            and t["review_required"] and not t["private_store"]
                            and not t["automatic_changes"] for t in sandbox))
        groups = ("registry", "workspace", "candidate", "runner", "evaluator",
                  "regression", "recovery", "reporting")
        self.assertEqual([t["group"] for t in sandbox], [g for g in groups for _ in range(5)])
        self.assertEqual(len({t["outcome"] for t in sandbox}), 40)
        self.assertEqual(sandbox[0]["outcome"], "closed_catalog")
        self.assertEqual(sandbox[-1]["outcome"], "no_promotion")
        transfer = tasks[285:330]
        self.assertTrue(all(t["kind"] == "generalization" and t["cleanup_verified"]
                            and t["review_required"] and not t["private_store"]
                            and not t["automatic_changes"] and not t["model_loaded"]
                            for t in transfer))
        sections = ("registry", "split", "learned", "controlled", "ablation", "evaluator",
                    "regression", "recovery", "reporting")
        self.assertEqual([t["group"] for t in transfer], [s for s in sections for _ in range(5)])
        self.assertEqual(len({t["outcome"] for t in transfer}), 45)
        self.assertEqual(transfer[0]["outcome"], "registered_y")
        self.assertEqual(transfer[-1]["outcome"], "manual_adoption")
        recovery = tasks[330:380]
        self.assertTrue(all(t["kind"] == "search_recovery" and t["cleanup_verified"]
                            and t["review_required"] and not t["private_store"]
                            and not t["automatic_changes"] and not t["model_loaded"]
                            for t in recovery))
        groups = ("diagnosis", "budget", "frontier", "feasibility", "strategy",
                  "evidence", "loops", "evaluation", "recovery", "reporting")
        self.assertEqual([t["group"] for t in recovery], [g for g in groups for _ in range(5)])
        self.assertEqual(len({t["outcome"] for t in recovery}), 50)
        self.assertEqual(recovery[0]["outcome"], "completed_reason")
        self.assertEqual(recovery[-1]["outcome"], "dev_verdict")
        study_rows = tasks[380:430]
        groups = ("registry", "schedule", "diagnosis", "evaluation", "coverage",
                  "failures", "costs", "quality", "partitions", "reporting")
        self.assertTrue(all(t["kind"] == "recovery_transfer" and t["cleanup_verified"]
                            and t["review_required"] and not t["private_store"]
                            and not t["automatic_changes"] and not t["model_loaded"]
                            for t in study_rows))
        self.assertEqual([t["group"] for t in study_rows], [g for g in groups for _ in range(5)])
        self.assertEqual(len({t["outcome"] for t in study_rows}), 50)
        self.assertEqual(study_rows[0]["outcome"], "registered_dev")
        self.assertEqual(study_rows[-1]["outcome"], "manual_review")

    def test_one_task_and_unknown_name(self):
        self.assertEqual(run_bench("S03")["attempted"], 1)
        with patch("astra.recovery_cases.run") as measured:
            self.assertEqual(run_bench("S331")["passed"], 1)
            measured.assert_not_called()
        with patch("astra.recovery_transfer_cases.run") as study:
            self.assertEqual(run_bench("S381")["passed"], 1)
            study.assert_not_called()
        with self.assertRaisesRegex(AstraError, "unknown_task"):
            run_bench("missing")

    def test_recovery_smoke_rejects_unverified_cleanup(self):
        with patch("astra.recovery_cases.run", return_value={"cleanup_verified": False}):
            task, = run_bench("S366")["tasks"]
        self.assertFalse(task["passed"])
        self.assertEqual(task["error"], "recovery_cleanup")

    def test_transfer_smoke_rejects_unverified_cleanup(self):
        with patch("astra.recovery_transfer_cases.run", return_value={"cleanup_verified": False}):
            task, = run_bench("S430")["tasks"]
        self.assertFalse(task["passed"])
        self.assertEqual(task["error"], "recovery_transfer_cleanup")

    def test_transfer_failure_cached_for_one_invocation_only(self):
        from astra.recovery_transfer_fixture import DEV

        with (patch("astra.bench.TASKS", ("S396", "S430")),
              patch("astra.recovery_transfer_cases.run", side_effect=AstraError("bad_study")) as run):
            first = run_bench()
            run.assert_called_once_with(DEV)
            self.assertEqual([t["error"] for t in first["tasks"]], ["bad_study", "bad_study"])
            run.reset_mock()
            second = run_bench("S430")
            run.assert_called_once_with(DEV)
            self.assertEqual(second["tasks"][0]["error"], "bad_study")

    def test_correct_answer_requires_dispatch_and_trace(self):
        for key in READ_TASKS:
            case = make_case(key)
            result = example(case)
            observed = list(case.actions)
            evaluate(case, result, observed)
            with self.assertRaisesRegex(AstraError, "dispatch_mismatch"):
                evaluate(case, result, [])
            with self.assertRaisesRegex(AstraError, "trajectory_mismatch"):
                evaluate(case, replace(result, trace=result.trace[:-1]), observed)
            with self.assertRaisesRegex(AstraError, "answer_mismatch"):
                evaluate(case, replace(result, answer="wrong"), observed)

    def test_unexpected_dispatch_cannot_be_hidden_by_correct_trace(self):
        case = make_case("S06")
        observed = list(case.actions)
        observed[1] = Action("git_log", {}, "ok")
        with self.assertRaisesRegex(AstraError, "dispatch_mismatch"):
            evaluate(case, example(case), observed)

    def test_repair_is_checked_against_all_examples(self):
        case = make_case("S04")
        broken = replace(case, files={**case.files, "cases.txt": "2,3,5\n5,1,999\n"})
        with self.assertRaisesRegex(AstraError, "repair_failed"):
            evaluate(broken, example(broken), list(broken.actions))

    def test_failure_count_does_not_drop_tasks(self):
        def one_failure(case, result, observed):
            if case.key == "S02":
                raise AstraError("answer_mismatch")
            evaluate(case, result, observed)

        with patch("astra.bench.evaluate", one_failure):
            report = run_bench()
        self.assertEqual((report["passed"], report["attempted"]), (429, 430))
        self.assertEqual(report["tasks"][1]["error"], "answer_mismatch")
        self.assertTrue(report["tasks"][-1]["passed"])
