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
    def test_end_to_end_all_twenty_five(self):
        report = run_bench()
        self.assertEqual((report["passed"], report["attempted"]), (25, 25))
        self.assertIsNone(report["model_score"])
        self.assertFalse(report["model_loaded"])
        self.assertEqual([t["id"] for t in report["tasks"]], list(TASKS))
        self.assertEqual(report["tasks"][4]["statuses"], ["line_range", "ok", "ok"])
        self.assertEqual(report["tasks"][5]["statuses"], ["ok", "permission_denied", "ok"])
        self.assertEqual(list(TASKS), [f"S{i:02}" for i in range(1, 26)])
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
                            and t["remaining_workers"] == 0 for t in tasks[15:]))
        self.assertTrue(tasks[15]["second_worker_refused"])
        self.assertTrue(tasks[17]["json_sse_match"] and tasks[17]["fixture_round_trip"])
        self.assertEqual((tasks[18]["calls"], tasks[19]["calls"]), (4, 6))
        self.assertEqual([s["passed"] for s in tasks[19]["tests"]], [2, 4])
        self.assertEqual(tasks[20]["statuses"], ["startup_timeout"])
        self.assertEqual((tasks[21]["cycles"], tasks[21]["restarts"]), (2, 1))
        self.assertEqual((tasks[22]["statuses"], tasks[22]["calls"]), (["missing_done"], 0))
        self.assertEqual((tasks[23]["statuses"], tasks[23]["rollbacks"]), (["cancelled"], 1))
        self.assertEqual(tasks[24]["cycles"], 10)

    def test_one_task_and_unknown_name(self):
        self.assertEqual(run_bench("S03")["attempted"], 1)
        with self.assertRaisesRegex(AstraError, "unknown_task"):
            run_bench("missing")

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
        self.assertEqual((report["passed"], report["attempted"]), (24, 25))
        self.assertEqual(report["tasks"][1]["error"], "answer_mismatch")
        self.assertTrue(report["tasks"][-1]["passed"])
