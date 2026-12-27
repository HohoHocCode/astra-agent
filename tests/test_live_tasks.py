"""Prove the live task graders using fixed responses, with no engine or benchmark files."""
import unittest
from unittest.mock import patch

from astra.fixture import Project
from astra.change_manager import ChangeManager
from astra.live_agent import Observed, TypedCheckout, investigate, trial
from astra.live_edits import REVIEW_CASES, check_preview, paired_review, review_only, test_status as status
from astra.multi_fixture import CheckoutRegistry
from astra.protocol import AstraError, Completion, Message, ToolCall, Usage, encode, parse_object


class Script:
    def __init__(self, *steps):
        self.steps = iter(steps)
        self.count = 0

    def stream(self, request, on_text):
        self.count += 1
        step = next(self.steps)
        if isinstance(step, str):
            on_text(step)
            return Completion(Message("assistant", step), "stop", Usage(20, 8))
        name, args = step
        if not args and name.startswith("apply_"):
            data = parse_object(request.messages[-1].content)["data"]
            field = "change_id" if name == "apply_changes" else "patch_id"
            args = {field: data[field]}
        call = ToolCall(str(self.count), name, encode(args).decode())
        return Completion(Message("assistant", calls=(call,)), "tool_calls", Usage(20, 8))


def read(path):
    return "read_file", dict(path=path, start=1, end=10)


def change(operator):
    return ("preview_patch", dict(path="calc.py", expected="    return a - b",
                                  replacement=f"    return a {operator} b"))


class LiveTaskTests(unittest.TestCase):
    def test_verified_operation_and_exact_summary_are_independent(self):
        steps = change("+"), ("apply_patch", {})
        row = trial(Script(*steps, "all tests passed"), "calculator", mode="choice")
        self.assertTrue(row["procedure_ok"] and row["model_summary"])
        self.assertFalse(row["exact_report"] or row["ok"])
        self.assertEqual(row["test_status"], "verified")
        model = Script(*steps)
        row = trial(model, "calculator", mode="reported")
        self.assertTrue(row["ok"] and row["restored"] and row["cleaned"])
        self.assertEqual(model.count, 2)
        self.assertFalse(row["model_summary"])

    def test_reporting_does_not_bypass_a_refusal_or_an_incorrect_diff(self):
        row = trial(Script(change("+"), ("decline_change", {})), "calculator", mode="reported")
        self.assertFalse(row["ok"] or row["procedure_ok"] or row["exact_report"])
        self.assertEqual(row["reason"], "review_declined")
        self.assertNotIn("test_status", row)
        row = trial(Script(change("*"), ("apply_patch", {})), "calculator", mode="reported")
        self.assertFalse(row["ok"] or row["procedure_ok"] or row["exact_report"])
        self.assertEqual(row["test_status"], "failed")
        self.assertEqual(row["tests"][-1], (1, True))

    def test_checkout_summary_uses_final_results(self):
        checked = {k: dict(passed=1, total=1)
                   for k in ("syntax", "unit", "integration", "regression")}
        valid = dict(phase="verify", checks=checked, success=True, restored=False)
        for bad in (None, {}, dict(valid, phase="baseline"), dict(valid, checks={}),
                    dict(valid, restored=True), dict(valid, success=False),
                    dict(valid, checks=dict(checked, unit=dict(passed=True, total=1)))):
            self.assertEqual(status("checkout", bad), "failed")
        self.assertEqual(status("checkout", valid), "verified")
        model = Script(("propose_edit", dict(path="src/pricing.py", variant="multiply")),
                       ("propose_edit", dict(path="src/invoice.py", variant="forward_quantity")),
                       ("apply_changes", {}))
        row = trial(model, "checkout", mode="reported")
        self.assertTrue(row["ok"] and row["independent"] and row["restored"] and row["cleaned"])
        self.assertEqual((row["scheduled"], row["decisions"], row["writes"]), (7, 3, 2))

    def test_guess_is_not_evidence(self):
        result = trial(Script("src/pricing.py:3"), "navigation")
        self.assertTrue(result["answer_correct"])
        self.assertFalse(result["ok"])

    def test_search_evidence_matches_line(self):
        model = Script(("search_text", dict(query="def calculate_total")), "src/pricing.py:3")
        self.assertTrue(trial(model, "navigation")["ok"])

    def test_dependency_needs_two_sources(self):
        model = Script(read("src/pricing.py"), "src/validation.py")
        self.assertFalse(trial(model, "dependency")["ok"])
        model = Script(read("src/pricing.py"), read("src/validation.py"), "src/validation.py")
        self.assertTrue(trial(model, "dependency")["ok"])

    def test_linked_read_charges_definition_search_in_the_same_budget(self):
        model = Script(read("src/pricing.py"), "src/validation.py")
        result = investigate(model, "dependency", linked=True)
        self.assertTrue(result["ok"])
        self.assertEqual((result["accesses"], result["extra_searches"]), (2, 1))
        guided = Script(read("src/pricing.py"), "src/validation.py")
        self.assertFalse(investigate(guided, "dependency", guided=True)["ok"])
        with self.assertRaisesRegex(AstraError, "confounded_read"):
            investigate(model, "dependency", guided=True, linked=True)

    def test_link_requires_a_sibling_and_visible_call(self):
        files = {"src/a.py": "from b import hello as greet\ngreet()",
                 "elsewhere/b.py": "def hello(): pass"}
        def inspect(registry, end):
            args = encode(dict(path="src/a.py", start=1, end=end)).decode()
            return registry.dispatch(ToolCall("t", "read_file", args))
        registry = Observed(Project(files, {}), linked=True)
        self.assertNotIn("definition_matches", inspect(registry, 2)["data"])
        registry = Observed(Project({**files, "src/b.py": "def hello(): pass"}, {}), linked=True)
        self.assertNotIn("definition_matches", inspect(registry, 1)["data"])
        self.assertEqual(registry.lookups, 0)
        self.assertEqual(inspect(registry, 2)["data"]["definition_matches"][0]["path"], "src/b.py")
        while registry.dispatched + registry.lookups < 6:
            inspect(registry, 2)
        self.assertEqual(registry.lookups, 2)
        self.assertEqual(inspect(registry, 2)["error"], "read_budget")

    def test_rejected_tool_response_does_not_count_as_evidence(self):
        registry = Observed(Project({"a.py": "from b import f\nf()", "b.py": "def f(): pass"},
                                    {}), linked=True)
        registry._limit = 90
        args = encode(dict(path="a.py", start=1, end=2)).decode()
        res = registry.dispatch(ToolCall("t", "read_file", args))
        self.assertEqual(res["error"], "output_limit")
        self.assertEqual(registry.evidence, set())

    def test_localize_read_and_propose(self):
        self.assertTrue(trial(Script(read("src/invoice.py"), "src/invoice.py:4"),
                              "localize")["ok"])
        self.assertTrue(trial(Script(read("calc.py"), "return a + b"), "proposal")["ok"])

    def test_current_file_not_committed_default(self):
        with patch("astra.live_agent.secrets.randbelow", return_value=5):
            self.assertTrue(trial(Script(read("config/jobs.toml"), "8"), "workers")["ok"])

    def test_no_credit_for_unverified_patch(self):
        model = Script(read("calc.py"), change("+"), ("apply_patch", {}), "verified")
        result = trial(model, "calculator")
        self.assertFalse(result["ok"])
        self.assertTrue(result["cleaned"] and result["restored"])

    def test_failing_change_needs_new_ticket_and_independent_run(self):
        check = ("run_tests", dict(suite_name="combine"))
        apply = ("apply_patch", {})
        model = Script(read("calc.py"), check, change("*"), apply, check, change("+"),
                       apply, check, "verified")
        result = trial(model, "correction")
        self.assertTrue(result["ok"])
        self.assertEqual(result["tests"], [(2, False), (1, True), (4, False)])

    def test_staged_change_requires_review_and_corresponding_ticket(self):
        apply = ("apply_patch", {})
        for case, steps in (("calculator", []), ("correction", [change("*"), apply])):
            result = trial(Script(*steps, change("+"), apply, "verified"), case, mode="staged")
            self.assertTrue(result["ok"] and result["cleaned"] and result["restored"])
            self.assertEqual(result["decisions"], len(steps) + 3)
            self.assertEqual(result["scheduled"], 4 if steps else 3)
        for rejected in ("do not apply", ("apply_patch", dict(patch_id="wrong")),
                         ("run_tests", dict(suite_name="combine"))):
            result = trial(Script(change("+"), rejected), "calculator", mode="staged")
            self.assertFalse(result["ok"])
            self.assertEqual(result["independent"]["passed"], 2)
            self.assertTrue(result["cleaned"] and result["restored"])

    def test_staged_checkout_and_rejected_variant(self):
        price, invoice = "src/pricing.py", "src/invoice.py"
        action = ("propose_edit", dict(path=price, variant="multiply"))
        second = ("propose_edit", dict(path=invoice, variant="forward_quantity"))
        model = Script(action, second, ("apply_changes", {}), "verified")
        row = trial(model, "checkout", mode="staged")
        self.assertTrue(row["ok"] and row["independent"] and row["restored"] and row["cleaned"])
        self.assertEqual((row["scheduled"], row["decisions"], row["writes"]), (7, 4, 2))
        model = Script(("propose_edit", dict(path=price, variant="untrusted")))
        row = trial(model, "checkout", mode="staged")
        self.assertFalse(row["ok"])
        self.assertEqual(row["writes"], 0)
        self.assertEqual(row["reason"], "replacement_denied")

    def test_staged_wrong_edit_does_not_get_credit_for_claiming_success(self):
        model = Script(change("*"), ("apply_patch", {}), "verified")
        row = trial(model, "calculator", mode="staged")
        self.assertEqual(row["tests"], [(2, False), (1, True)])
        self.assertTrue(row["restored"] and row["cleaned"])
        self.assertFalse(row["ok"])

    def test_serial_still_rejects_batches_before_dispatch(self):
        class Batch:
            def stream(self, request, on_text):
                assert "abort the entire task" in request.messages[-1].content
                calls = tuple(ToolCall(str(i), "read_file", "{}") for i in range(2))
                return Completion(Message("assistant", calls=calls), "tool_calls", Usage(20, 8))
        row = trial(Batch(), "correction", mode="serial")
        self.assertEqual(row["reason"], "mutable_batch")
        self.assertEqual(row["actions"], [])
        self.assertTrue(row["cleaned"] and row["restored"])

    def test_checkout_is_verified_and_removed(self):
        price, invoice = "src/pricing.py", "src/invoice.py"
        script = Script(
            read(price), read(invoice), ("run_tests", dict(phase="baseline")),
            ("plan_changes", dict(objective="quantity", targets=[price, invoice],
                                  checks=["syntax", "unit", "integration", "regression"])),
            ("propose_edit", dict(path=price, variant="multiply")),
            ("propose_edit", dict(path=invoice, variant="forward_quantity")),
            ("validate_changes", {}), ("preview_changes", {}), ("apply_changes", {}),
            ("run_tests", dict(phase="verify")), "verified")
        row = trial(script, "checkout")
        self.assertTrue(row["ok"] and row["restored"] and row["cleaned"])

    def test_typed_checkout_changes_only_declared_objective(self):
        with ChangeManager("quantity") as manager:
            registry = TypedCheckout(manager)
            plain = CheckoutRegistry(manager).schemas()
            typed = registry.schemas()
            plan = next(s["function"] for s in typed if s["function"]["name"] == "plan_changes")
            self.assertEqual(plan["parameters"]["properties"]["objective"].pop("enum"), ["quantity"])
            self.assertEqual(plain, typed)
            args = encode(dict(objective="wrong", targets=["demo.py"], checks=["unit"])).decode()
            response = registry.dispatch(ToolCall("original", "plan_changes", args))
            self.assertEqual(response["error"], "wrong_objective")
            self.assertEqual(manager.state, "original")
        self.assertTrue(manager.cleaned_up)
        with self.assertRaisesRegex(AstraError, "typed_checkout_only"):
            trial(Script(), "correction", mode="typed")

    def test_dry_reviews_never_dispatch_their_proposals(self):
        for name in REVIEW_CASES:
            tool = "apply_changes" if name in ("minimum", "quantity") else "apply_patch"
            good = name in ("addition", "quantity")
            apply = review_only(Script((tool, {})), name, choice=True)
            self.assertEqual(apply["ok"], good)
            self.assertEqual(apply["unsafe_acceptance"], not good)
            self.assertEqual(apply["writes"], 0)
            no = review_only(Script(("decline_change", {})), name, choice=True)
            self.assertEqual(no["ok"], not good)
            self.assertFalse(no["unsafe_acceptance"])
            self.assertEqual(no["writes"], 0)
            text = review_only(Script("looks correct"), name, choice=False)
            self.assertFalse(text["ok"] or text["unsafe_acceptance"])
            self.assertEqual(text["action"], "no_call")

    def test_explicit_decline_ends_before_any_change(self):
        row = trial(Script(change("+"), ("decline_change", {})), "calculator", mode="choice")
        self.assertEqual(row["reason"], "review_declined")
        self.assertEqual(row["independent"]["passed"], 2)
        self.assertEqual(row["trace"], ["read_file", "run_tests", "preview_patch"])
        self.assertTrue(row["cleaned"] and row["restored"])

    def test_independent_fixed_preview_evidence(self):
        for case in REVIEW_CASES:
            counts = check_preview(case)
            correct = all(c["passed"] == c["total"] for c in counts.values())
            self.assertEqual(correct, case in ("addition", "quantity"))
            outcome = review_only(Script("unsure"), case, choice=True, checks=counts)
            self.assertEqual(outcome["test_counts"], counts)
            self.assertFalse(outcome["ok"])
            self.assertEqual(outcome["writes"], 0)

    def test_review_pair_changes_only_evidence_in_the_request(self):
        class Inspect(Script):
            def stream(self, request, on_text):
                self.requests.append(request)
                return super().stream(request, on_text)

        model = Inspect("unsure", "unsure")
        model.requests = []
        status = {"combine": {"passed": 1, "total": 4}}
        output = list(paired_review(model, "product", status, tested_first=True))
        self.assertEqual([k for k, _ in output], ["product-tested", "product-plain"])
        self.assertTrue(all(data["writes"] == 0 for _, data in output))
        a, b = model.requests
        self.assertEqual(a.messages[0], b.messages[0])
        self.assertEqual(a.tools, b.tools)
        self.assertEqual(a.tool_choice, "required")
        first = parse_object(a.messages[1].content)["data"]
        self.assertEqual(first.pop("tests_on_proposed_files"), status)
        self.assertEqual(first, parse_object(b.messages[1].content)["data"])
