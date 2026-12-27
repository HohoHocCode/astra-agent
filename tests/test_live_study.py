"""Offline research harness controls with no current or sealed Check inputs."""
import unittest

from astra.live_study import (
    ARMS, CONTEXTS, EvidenceTools, act, plan, render, source, study,
)
from astra.protocol import AstraError, Completion, Message, ToolCall, Usage, encode, parse_object
from astra.route_cases import ENTRY, fixture
from astra.route_search import Topology
from astra.study_report import paired


class Abstain:
    def stream(self, request, _):
        return Completion(Message("assistant", "abstain"), "stop", Usage(30, 2))


class RouteArmsTests(unittest.TestCase):
    def test_value_clarification_changes_only_the_snapshot_system_prompt(self):
        class Capture(Abstain):
            def stream(self, request, callback):
                self.seen = request.wire(True)
                return super().stream(request, callback)

        for name in (*CONTEXTS, "direct", "det_llm", "off", "exact", "structural"):
            a, b = Capture(), Capture()
            x = study(a, "dev", 1, name)
            y = study(b, "dev", 1, "value_" + name)
            self.assertEqual(x["context_bytes"], y["context_bytes"])
            self.assertEqual(x["reads"], y["reads"])
            self.assertEqual(y["arm"], "value_" + name)
            one = a.seen["messages"].pop(0)["content"]
            two = b.seen["messages"].pop(0)["content"]
            self.assertTrue(two.startswith(one) and "src/m123.py:9" in two)
            self.assertEqual(a.seen, b.seen)
        with self.assertRaisesRegex(AstraError, "unknown_arm"):
            study(Abstain(), "dev", 0, "value_react")

    def sample(self, arm="P01", index=1, ok=True):
        rows = [dict(prompt=38, cached=8, generated=7, prefill_ms=3, decode_ms=4,
                     offered=3, accepted=2, visible_s=.5, server_ttft_s=.4, wall_s=.8,
                     calls=0, total_s=1.1)]
        return dict(case=f"dev-{index:02}-{arm}", rows=rows,
                    result=dict(index=index, split="dev", arm=arm, ok=ok, budget=6,
                                answer_correct=ok, supported=True, revision="base", reads=2))

    def test_compare_paired_settings_and_reject_duplicate_or_missing_jobs(self):
        cells = [self.sample(), self.sample("P02", ok=False)]
        report = paired(cells, "P01", ["P02"])
        self.assertEqual(report["differences"]["P02"]["harmful"], ["dev-01-6-base"])
        self.assertEqual(report["reserved"]["success"], 1)
        for invalid in (cells + [cells[1]], cells + [self.sample(index=0)], cells[:1]):
            with self.assertRaises(AstraError):
                paired(invalid, "P01", ["P02"])
        cells[1]["result"]["budget"] = 4
        with self.assertRaisesRegex(AstraError, "unpaired_trials"):
            paired(cells, "P01", ["P02"])

    def test_minimal_reuse_disclosed_and_no_inference_explicit(self):
        no_call = self.sample("hybrid")
        no_call["rows"] = []
        no_call["result"]["plans"] = 0
        cells = [self.sample(), no_call]
        report = paired(cells, "react", ["hybrid"], reuse_minimal=True)
        self.assertEqual(report["reused_p01"], ["dev-01-6-base"])
        self.assertEqual(report["arms"]["hybrid"]["no_inference"], 1)
        with self.assertRaisesRegex(AstraError, "duplicate_study_row"):
            paired(cells + [self.sample("react")], "react", ["hybrid"], reuse_minimal=True)
        cells[0]["rows"] = []
        with self.assertRaisesRegex(AstraError, "missing_model_decision"):
            paired(cells, "P01", ["hybrid"])

    def test_recovery_charges_failed_and_cached_calls(self):
        class Replay:
            count = 0
            def stream(self, request, _):
                self.count += 1
                if self.count == 4:
                    self.left = [parse_object(m.content)["remaining_after_call"]
                                 for m in request.messages if m.role == "tool"]
                    return Completion(Message("assistant", "NONE"), "stop", Usage(200, 1))
                op = "get_project_structure" if self.count != 2 else "unregistered"
                cmp = Message("assistant", calls=(ToolCall(str(self.count), op, "{}"),))
                return Completion(cmp, "tool_calls", Usage(50, 10))

        replay = Replay()
        problem, _ = fixture("dev", 1, budget=4)
        _, _, info = act(problem, replay, "recovery")
        self.assertEqual(replay.left, [3, 2, 1])
        self.assertEqual((info["reused"], info["invalid"]), (1, 1))

    def test_no_granted_writes(self):
        problem, _ = fixture("dev", 1)
        registry = EvidenceTools(problem, "P01", "recovery")
        self.assertEqual({s["function"]["name"] for s in registry.schemas()},
                         {"inspect_source", "get_project_structure", "file_metadata"})
        bad = registry.dispatch(ToolCall("one", "apply_patch", "{}"))
        self.assertFalse(bad["ok"])
        doc = registry.inspect(ENTRY)
        self.assertNotIn("src/archived.py", doc["unread"])
        self.assertNotIn("K0000000", str(doc))

    def test_no_phantom_context(self):
        task, _ = fixture("dev", 1)
        seq = [ENTRY, *list(Topology(task).paths.values())[1:], ENTRY]
        docs = [source(task.files, item) for item in seq]
        for mode in CONTEXTS:
            visible, retained = render(docs, mode, task.zone)
            self.assertNotIn("archived", visible)
            self.assertLessEqual(set(retained), set(seq))
            if mode == "C05":
                self.assertEqual(len(retained), 2)

    def test_each_arm_invokes_only_bounded_choices(self):
        for name in ARMS:
            with self.subTest(arm=name):
                row = study(Abstain(), "dev", 1, name)
                self.assertEqual(row["arm"], name)
                if name != "hybrid":
                    self.assertFalse(row["ok"])

    def test_unknown_model_path_cannot_be_executed(self):
        class Plan:
            def stream(self, request, _):
                msg = Message("assistant", encode({"paths": ["src/archived.py"]}).decode())
                return Completion(msg, "stop", Usage(10, 5))

        task, _ = fixture("dev", 1)
        _, reads, notes = plan(task, Plan(), "llm_det")
        self.assertEqual(reads, [ENTRY])
        self.assertEqual(notes["invalid"], 1)

    def test_native_plan_shares_the_validator_and_traversal(self):
        class Planner:
            def __init__(self, ranked, call_name="rank_sources"):
                self.args = encode(dict(paths=ranked)).decode()
                self.call_name = call_name

            def stream(self, request, _):
                self.request = request
                if request.tools:
                    call = ToolCall("one", self.call_name, self.args)
                    return Completion(Message("assistant", calls=(call,)), "tool_calls", Usage(60, 9))
                return Completion(Message("assistant", self.args), "stop", Usage(40, 7))

        task, _ = fixture("dev", 2)
        order = [p for p in Topology(task).paths.values() if p != ENTRY]
        plain, native = Planner(order), Planner(order)
        self.assertEqual(plan(task, plain, "llm_det"), plan(task, native, "typed_plan"))
        self.assertEqual(plain.request.messages[1], native.request.messages[1])
        self.assertEqual(native.request.tool_choice, "required")
        self.assertEqual(native.request.max_tokens, 160)
        props = native.request.tools[0]["function"]["parameters"]["properties"]
        self.assertEqual(props["paths"]["items"]["enum"], order)
        for bad in (Planner([]), Planner(order * 2), Planner(["src/archived.py"]),
                    Planner(order, "unlisted"), Planner([{}])):
            answer, reads, info = plan(task, bad, "typed_plan")
            self.assertEqual((answer, reads, info["invalid"]), ("", [ENTRY], 1))

    def test_fixed_plan_reports_losses_without_a_second_model(self):
        table = paired([self.sample("llm_det", 0, False), self.sample("typed_plan", 0, False)],
                       "llm_det", ["typed_plan"])
        self.assertEqual(table["fixed_order"], dict(success=1, reads=2, gains=[],
                                                    losses=["dev-00-6-base"]))
