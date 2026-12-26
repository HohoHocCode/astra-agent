from dataclasses import replace
import unittest

from astra.plan_schema import VERSION
from astra.plan_validator import validate
from astra.planning_fixture import CHECK, DEV, TASKS, task
from astra.planning_labels import GOLD
from astra.planning_report import diagram
from astra.protocol import AstraError
from astra.replanner import revise
from astra.task_decomposer import decompose
from astra.task_scheduler import choose
from astra.task_understanding import understand


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.plan = decompose(understand(task("P03")[1]))
        self.states = {s.id: "PENDING" for s in self.plan.steps}

    def modified(self, index, **fields):
        steps = list(self.plan.steps)
        steps[index] = replace(steps[index], **fields)
        return replace(self.plan, steps=tuple(steps))

    def test_frozen_partitions(self):
        self.assertEqual((len(DEV), len(CHECK)), (16, 8))
        self.assertFalse(set(DEV) & set(CHECK))
        self.assertEqual(set(GOLD), set(TASKS))

    def test_unknown_task(self):
        with self.assertRaisesRegex(AstraError, "unknown_task"):
            task("outside")

    def test_forms(self):
        for key, kind in (("P01", "locate_symbol"), ("P02", "explain_module"),
                          ("P03", "trace_execution"), ("P04", "trace_bug"),
                          ("P05", "impact_analysis"), ("P07", "find_tests"),
                          ("P09", "compare_implementations")):
            self.assertEqual(understand(task(key)[1]).intent, kind)

    def test_unsafe_and_unknown(self):
        self.assertEqual(understand("Run shell to edit source").intent, "unsafe")
        self.assertEqual(understand("Look at this").intent, "unknown")
        with self.assertRaisesRegex(AstraError, "unsupported_goal"):
            decompose(understand("Look at this"))

    def test_plan_schema(self):
        self.assertEqual(validate(self.plan).wire()["version"], VERSION)
        self.assertTrue(all(s.required_evidence for s in self.plan.steps))

    def test_version(self):
        with self.assertRaisesRegex(AstraError, "invalid_contract"):
            validate(replace(self.plan, version="future"))

    def test_write_denied(self):
        with self.assertRaisesRegex(AstraError, "permission_denied"):
            validate(self.modified(2, action="apply_changes"))

    def test_permissions(self):
        with self.assertRaisesRegex(AstraError, "invalid_contract"):
            validate(replace(self.plan, permissions=("read_only", "write")))

    def test_missing_proof_requirement(self):
        with self.assertRaisesRegex(AstraError, "missing_evidence_contract"):
            validate(self.modified(1, required_evidence=""))

    def test_duplicate_step(self):
        with self.assertRaisesRegex(AstraError, "duplicate_step"):
            validate(self.modified(1, id="T01"))

    def test_orphan_dependency(self):
        with self.assertRaisesRegex(AstraError, "invalid_dependency"):
            validate(self.modified(2, depends_on=("T42",)))

    def test_cycle(self):
        with self.assertRaisesRegex(AstraError, "plan_cycle"):
            validate(self.modified(0, depends_on=("T06",)))

    def test_orphan_step(self):
        with self.assertRaisesRegex(AstraError, "orphan_step"):
            validate(self.modified(-1, depends_on=("T04",)))

    def test_attempt_ceiling(self):
        with self.assertRaisesRegex(AstraError, "attempt_limit"):
            validate(self.modified(1, attempt=3))

    def test_cumulative_step_limit(self):
        with self.assertRaisesRegex(AstraError, "step_limit"):
            revise(self.plan, self.plan.steps[2], self.states, 12, 0)

    def test_revision_limit(self):
        with self.assertRaisesRegex(AstraError, "revision_limit"):
            revise(self.plan, self.plan.steps[2], self.states, 7, 2)

    def test_replacement_revalidates_consumer(self):
        plan, ids = revise(self.plan, self.plan.steps[2], self.states, 7, 0, narrow=True)
        self.assertEqual(ids, {"T03": "T08"})
        self.assertEqual(plan.steps[2].action, "read_symbol")
        self.assertEqual(plan.steps[3].depends_on, ("T08",))
        self.assertEqual(plan.steps[2].attempt, 2)

    def test_existing_consumer_gets_new_id(self):
        self.states.update(T03="COMPLETED", T04="FAILED")
        plan, ids = revise(self.plan, self.plan.steps[2], self.states, 7, 0)
        self.assertEqual(ids, {"T03": "T08", "T04": "T09"})
        self.assertEqual(plan.steps[4].depends_on, ("T09",))

    def test_scheduler_join(self):
        plan = validate(decompose(understand(task("P09")[1])))
        states = {s.id: "PENDING" for s in plan.steps}
        sequence = []
        for _ in plan.steps:
            step = choose(plan, states)
            self.assertTrue(all(states[k] == "COMPLETED" for k in step.depends_on))
            states[step.id] = "COMPLETED"
            sequence.append(step.id)
        self.assertEqual(sequence, ["T01", "T02", "T04", "T03", "T05", "T06"])

    def test_scheduler_dead_end(self):
        self.states["T01"] = "FAILED"
        with self.assertRaisesRegex(AstraError, "no_progress"):
            choose(self.plan, self.states)

    def test_mermaid(self):
        self.assertIn("T02 --> T03", diagram(self.plan))
        self.assertEqual(diagram(self.plan).count(" --> "), 6)
