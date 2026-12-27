"""No model, installed engine or Check samples involved."""
import unittest

from astra.live_study import study
from astra.protocol import Completion, Message, ToolCall, Usage, encode
from astra.route_binding import diagnostic, resolve
from astra.route_cases import ENTRY, fixture
from astra.route_search import Topology


class Reads:
    def __init__(self, *values):
        self.steps = iter(values)
        self.requests = []

    def stream(self, request, callback):
        self.requests.append(request)
        step = next(self.steps)
        if isinstance(step, str):
            return Completion(Message("assistant", step), "stop", Usage(20, 7))
        calls = tuple(ToolCall(f"r{len(self.requests)}_{i}", "inspect_source",
                               encode(dict(path=path)).decode()) for i, path in enumerate(step))
        return Completion(Message("assistant", calls=calls), "tool_calls", Usage(20, 7))


class BindingTests(unittest.TestCase):
    def test_missing_ancestor_and_unreachable_literal_cannot_supply_proof(self):
        problem, ref = fixture("dev", 0)
        graph = Topology(problem)
        leaf = graph.paths[(0,)]
        self.assertIsNone(resolve(problem, graph, {leaf}))
        self.assertIsNone(resolve(problem, graph, {ENTRY, "src/archived.py"}))
        self.assertEqual(resolve(problem, graph, {ENTRY, leaf}), ref.answer)

    def test_absence_requires_each_connected_source(self):
        problem, _ = fixture("dev", 7)
        graph = Topology(problem)
        paths = set(graph.paths.values())
        self.assertEqual(resolve(problem, graph, paths), "NONE")
        for path in paths:
            self.assertIsNone(resolve(problem, graph, paths - {path}))

    def test_binding_reuses_prefix_and_omits_only_a_proven_answer(self):
        task, ref = fixture("dev", 0)
        leaf = Topology(task).paths[(0,)]
        bound = Reads([ENTRY], [leaf])
        control = Reads([ENTRY], [leaf], ref.answer)
        result = study(bound, "dev", 0, "bind")
        self.assertTrue(result["ok"] and result["bound"])
        self.assertEqual(result["reads"], 2)
        self.assertTrue(study(control, "dev", 0, "P01")["ok"])
        self.assertEqual(len(bound.requests), 2)
        self.assertEqual(bound.requests, control.requests[:-1])
        guess = study(Reads(ref.answer), "dev", 0, "bind")
        self.assertTrue(guess["answer_correct"])
        self.assertFalse(guess["bound"] or guess["supported"] or guess["ok"])

    def test_batches_are_accepted_or_rejected_in_full(self):
        task, ref = fixture("dev", 0, budget=4)
        leaf = Topology(task).paths[(0,)]
        passed = study(Reads([leaf, ENTRY]), "dev", 0, "bind", budget=4)
        self.assertTrue(passed["bound"] and passed["ok"])
        over = study(Reads([ENTRY, leaf, leaf, ENTRY, leaf]), "dev", 0, "bind", budget=4)
        self.assertEqual((over["reads"], over["stop"], over["ok"]), (0, "call_limit", False))
        repeat = study(Reads([ENTRY], [ENTRY], [ENTRY]), "dev", 0, "bind", budget=4)
        self.assertEqual((repeat["reads"], repeat["stop"]), (1, "repeat_limit"))

    def test_diagnostic_flags_never_relax_exact_answer(self):
        task, ref = fixture("dev", 0)
        leaf = Topology(task).paths[(0,)]
        reply = study(Reads([ENTRY, leaf], "Answer: " + ref.answer), "dev", 0, "format")
        self.assertTrue(reply["extra_text"] and reply["contains_citation"] and reply["contains_value"])
        self.assertFalse(reply["syntax"] or reply["ok"])
        self.assertTrue(diagnostic(ref.answer, ref.answer)["syntax"])
        self.assertIsNone(diagnostic("NONE", "NONE")["contains_citation"])
