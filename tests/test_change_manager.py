import os
import subprocess
import unittest
from unittest.mock import patch

from astra import checkout_suite as s
from astra.change_manager import ChangeManager, _bounds, run_suite
from astra.multi_fixture import CheckoutRegistry
from astra.protocol import AstraError, ToolCall, encode


def plan(m, *, bad=False):
    m.create_plan(m.objective, list(s.TARGETS[m.objective]), list(s.CHECKS))
    if m.objective == "validated_quantity":
        m.propose(s.PRICE, "validated")
        m.propose(s.VALIDATION, "check_quantity")
    else:
        m.propose(s.PRICE, "minimum_price" if bad else "multiply")
    m.propose(s.INVOICE, "forward_quantity")
    m.validate()
    return m.preview()["change_id"]


def dispatch(registry, name, **args):
    return registry.dispatch(ToolCall("tool", name, encode(args).decode()))


class GroupTests(unittest.TestCase):
    def test_required_targets_suite_and_read_only_grants(self):
        with ChangeManager("quantity") as m:
            read_only = CheckoutRegistry(m, read_only=True)
            self.assertEqual(dispatch(read_only, "apply_changes", change_id="foreign")["error"],
                             "permission_denied")
            tools = CheckoutRegistry(m)
            for targets, checks, reason in [
                ([s.PRICE], list(s.CHECKS), "incomplete_plan"),
                ([*s.PAIR, s.FORMAT, s.VALIDATION], list(s.CHECKS), "incomplete_plan"),
                (list(s.PAIR), ["unit"], "required_tests"),
                ([s.PRICE, s.PRICE], list(s.CHECKS), "invalid_arguments"),
                ([{}], list(s.CHECKS), "invalid_arguments"),
            ]:
                row = dispatch(tools, "plan_changes", objective=m.objective,
                               targets=targets, checks=checks)
                self.assertEqual(row["error"], reason)
            self.assertEqual(m.state, "original")
            self.assertEqual(m.snapshot(), m.original)

    def test_protected_files_and_arbitrary_edits_denied(self):
        with ChangeManager("quantity") as m:
            m.create_plan(m.objective, list(s.PAIR), list(s.CHECKS))
            for path in ("tests/test_unit.py", "project.toml", "../pricing.py", s.FORMAT):
                with self.assertRaisesRegex(AstraError, "path_not_available"):
                    m.propose(path, "multiply")
            with self.assertRaisesRegex(AstraError, "replacement_denied"):
                m.propose(s.PRICE, "return unit_price")
            with self.assertRaisesRegex(AstraError, "incomplete_changes"):
                m.validate()
            with self.assertRaisesRegex(AstraError, "validation_required"):
                m.preview()

    def test_no_stale_read_and_no_ticket_reuse(self):
        with ChangeManager("quantity") as m:
            tools = CheckoutRegistry(m)
            m.test("baseline")
            ticket = plan(m)
            def read():
                return dispatch(tools, "read_file", path=s.PRICE, start=3, end=3)["data"]["lines"]
            original = read()
            m.apply(ticket)
            self.assertNotEqual(read(), original)
            self.assertTrue(dispatch(tools, "search_text", query="unit_price * quantity")
                            ["data"]["matches"])
            with self.assertRaisesRegex(AstraError, "invalid_change"):
                m.apply(ticket)
            self.assertEqual(dispatch(tools, "get_change_status")["data"]["state"], "applied")
            self.assertEqual(dispatch(tools, "rollback_changes")["data"]["restored"],
                             list(reversed(s.PAIR)))
            self.assertEqual(read(), original)
            self.assertNotIn(ticket, repr(tools.trace))

    def test_preview_is_bound_to_plan_and_baseline(self):
        with ChangeManager("quantity") as m:
            ticket = plan(m)
            with self.assertRaisesRegex(AstraError, "baseline_required"):
                m.apply(ticket)
            self.assertFalse(m.writes)
        with ChangeManager("quantity") as m:
            m.test("baseline")
            ticket = plan(m)
            m.proposals[s.PRICE] = s.BAD_PRICE
            with self.assertRaisesRegex(AstraError, "invalid_change"):
                m.apply(ticket)
            self.assertFalse(m.writes)

    def test_identical_second_attempt_is_blocked(self):
        with ChangeManager("quantity") as m:
            m.test("baseline")
            m.apply(plan(m, bad=True))
            self.assertTrue(m.test("verify")["restored"])
            with self.assertRaisesRegex(AstraError, "repeat_patch"):
                plan(m, bad=True)
            self.assertEqual(m.snapshot(), m.original)

    def test_attempt_budget_after_two_rolled_back_writes(self):
        with ChangeManager("quantity") as m:
            m.test("baseline")
            m.apply(plan(m, bad=True))
            m.rollback()
            m.apply(plan(m))
            m.rollback()
            with self.assertRaisesRegex(AstraError, "attempt_limit"):
                plan(m)

    def test_file_manifest_and_total_limits(self):
        with self.assertRaisesRegex(AstraError, "fixture_limit"):
            _bounds({"a.py": "x" * 32769})
        with self.assertRaisesRegex(AstraError, "fixture_limit"):
            _bounds({f"{n}.py": "" for n in range(9)})
        with self.assertRaisesRegex(AstraError, "fixture_limit"):
            _bounds({f"{n}.txt": "x" * 32768 for n in range(9)})

    def test_immutable_suite_and_link_checks(self):
        with ChangeManager("quantity") as m:
            m.test("baseline")
            ticket = plan(m)
            (m.root / "tests/test_unit.py").write_bytes(b"changed")
            with self.assertRaisesRegex(AstraError, "fixture_changed"):
                m.apply(ticket)
            self.assertFalse(m.writes)
        with ChangeManager("quantity") as m:
            os.link(m.root / s.PRICE, m.root / "link")
            with self.assertRaisesRegex(AstraError, "fixture_changed"):
                m.snapshot()

    def test_bad_child_result_and_timeout_revert_every_byte(self):
        for response, code in [
            (subprocess.CompletedProcess([], 0, b"{}"), "invalid_suite_result"),
            (subprocess.TimeoutExpired("checkout", 5), "suite_timeout"),
        ]:
            with ChangeManager("validated_quantity") as m:
                m.test("baseline")
                m.apply(plan(m))
                with patch("astra.change_manager.subprocess.run", side_effect=[response]):
                    with self.assertRaisesRegex(AstraError, code):
                        m.test("verify")
                self.assertEqual(m.snapshot(), m.original)
                self.assertEqual(m.restorations, [list(reversed(s.TRIPLE))])

    def test_interruption_on_third_replace_removes_staging(self):
        with ChangeManager("validated_quantity") as m:
            m.test("baseline")
            ticket = plan(m)
            install = m._install
            def fail_after_install(file, name):
                install(file, name)
                if m.state == "applying" and name == s.VALIDATION:
                    raise KeyboardInterrupt
            with patch.object(m, "_install", fail_after_install):
                with self.assertRaises(KeyboardInterrupt):
                    m.apply(ticket)
            self.assertEqual(m.snapshot(), m.original)
            self.assertEqual(m.restorations, [list(reversed(s.TRIPLE))])
            self.assertEqual({f.relative_to(m.root).as_posix()
                              for f in m.root.rglob("*") if f.is_file()}, set(m.original))
        self.assertTrue(m.cleaned_up)

    def test_foreign_bytes_are_not_overwritten_on_rollback(self):
        with self.assertRaisesRegex(AstraError, "rollback_incomplete"):
            with ChangeManager("quantity") as m:
                m.test("baseline")
                m.apply(plan(m))
                invoice = m.root / s.INVOICE
                invoice.write_bytes(b"external")
                with self.assertRaisesRegex(AstraError, "rollback_incomplete"):
                    m.rollback()
                self.assertEqual(invoice.read_bytes(), b"external")
                self.assertEqual(m._read(s.PRICE), m.original[s.PRICE].encode())
                with self.assertRaisesRegex(AstraError, "fixture_inactive"):
                    m.snapshot()
        self.assertEqual(m.state, "rollback_incomplete")
        self.assertTrue(m.cleaned_up)

    def test_no_partial_migration_passes_the_independent_grader(self):
        for objective, paths in s.TARGETS.items():
            fixed = {s.PRICE: s.NEW_PRICE if paths == s.PAIR else s.STRICT_PRICE,
                     s.INVOICE: s.NEW_INVOICE, s.VALIDATION: s.NEW_VALIDATION}
            for missing in paths:
                source = {**s.SOURCE, **{p: fixed[p] for p in paths if p != missing}}
                self.assertFalse(run_suite(objective, source)["success"])

    def test_grader_rejects_untested_source(self):
        foreign = {**s.SOURCE, s.PRICE: s.NEW_PRICE + "\npass"}
        with self.assertRaisesRegex(AstraError, "unexpected_source"):
            run_suite("quantity", foreign)
        with self.assertRaises(ValueError):
            s._trusted(foreign)
