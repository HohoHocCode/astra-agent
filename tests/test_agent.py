import unittest
from unittest.mock import patch

from astra.agent import Limits, run
from astra.fixture import Project
from astra.mock import FixtureHandler, MockBackend, USAGE, chunk, sse
from astra.protocol import AstraError, Completion, Message, ToolCall, Usage, parse_object
from astra.scenario import _call, run_scenario
from astra.tools import Registry


def calls(*items):
    return Completion(Message("assistant", calls=items), "tool_calls", Usage(20, 3), "hidden")


def answer(content="done"):
    return Completion(Message("assistant", content), "stop", Usage(10, 2))


class Sequence:
    """Return vetted protocol objects so budget tests need no sockets."""

    def __init__(self, *replies):
        self.replies = iter(replies)
        self.history = []

    def stream(self, request, on_text):
        self.history.append(request.wire(True))
        return next(self.replies)


def tree(identity):
    return ToolCall(identity, "get_project_structure", "{}")


class AgentTests(unittest.TestCase):
    def setUp(self):
        project = Project({"example.txt": "A harmless example\n"}, {})
        self.registry = Registry(project, frozenset({"get_project_structure", "read_file"}))

    def test_multiple_calls_and_result_ids(self):
        read = ToolCall("b", "read_file", '{"path":"example.txt","start":1,"end":1}')
        backend = Sequence(calls(tree("a"), read), answer())
        result = run(backend, self.registry, "inspect")
        self.assertEqual((result.steps, result.prompt_tokens, result.generated_tokens), (2, 30, 5))
        self.assertEqual([item.status for item in result.trace], ["ok", "ok"])
        history = backend.history[-1]["messages"]
        self.assertEqual([m["tool_call_id"] for m in history[-2:]], ["a", "b"])
        self.assertNotIn("hidden", repr(history))
        self.assertEqual(parse_object(history[-1]["content"])["data"]["lines"],
                         ["A harmless example"])

    def test_fresh_ids_do_not_bypass_repeat_limit(self):
        one = ToolCall("a", "read_file", '{"path":"example.txt","start":1,"end":1}')
        two = ToolCall("b", "read_file", '{"start":1, "end":1, "path":"example.txt"}')
        with self.assertRaisesRegex(AstraError, "repeat_limit"):
            run(Sequence(calls(one), calls(two)), self.registry, "inspect", Limits(repeats=1))

    def test_precheck_whole_batch(self):
        with patch.object(self.registry, "dispatch") as dispatch:
            for reason, batch, limits in [
                ("duplicate_tool_id", calls(tree("a"), tree("a")), Limits()),
                ("call_limit", calls(tree("a"), tree("b")), Limits(calls=1)),
                ("step_limit", calls(tree("a")), Limits(steps=1)),
                ("token_limit", calls(tree("a")), Limits(generated_tokens=3)),
                ("incomplete_reply", Completion(Message("assistant", "text"), "length", Usage(1, 1)),
                 Limits()),
            ]:
                with self.subTest(reason=reason), self.assertRaisesRegex(AstraError, reason):
                    run(Sequence(batch), self.registry, "inspect", limits)
            dispatch.assert_not_called()

    def test_duplicate_id_across_turns(self):
        with self.assertRaisesRegex(AstraError, "duplicate_tool_id"):
            run(Sequence(calls(tree("same")), calls(tree("same"))), self.registry, "inspect")

    def test_deadline_checked_after_backend_before_tool(self):
        ticks = iter([0, 0.5, 1])
        with patch.object(self.registry, "dispatch") as dispatch:
            with self.assertRaisesRegex(AstraError, "time_limit"):
                run(Sequence(calls(tree("a"))), self.registry, "inspect",
                    Limits(seconds=1), clock=lambda: next(ticks))
            dispatch.assert_not_called()

    def test_remaining_budget_propagates_to_requests(self):
        backend = Sequence(calls(tree("a")), answer())
        run(backend, self.registry, "inspect", Limits(generated_tokens=5))
        self.assertEqual([item["max_tokens"] for item in backend.history], [5, 2])

    def test_invalid_limits(self):
        for args in ({"calls": True}, {"repeats": -1}, {"steps": 0}, {"errors": -1},
                     {"seconds": float("inf")}, {"generated_tokens": 0}):
            with self.assertRaises(AstraError):
                Limits(**args)

    def test_failure_limit_and_trace_redaction(self):
        bad = ToolCall("a", "untrusted-name", '{"private":"never-log-this"}')
        with self.assertRaisesRegex(AstraError, "tool_error_limit"):
            run(Sequence(calls(bad)), self.registry, "inspect", Limits(errors=0))
        result = run(Sequence(calls(bad), answer()), self.registry, "inspect")
        self.assertEqual(result.trace[0].tool, "unknown")
        self.assertNotIn("never-log-this", repr(result))
        self.assertNotIn("untrusted-name", repr(result))

    def test_http_round_trip_recovers_after_permission_denial(self):
        class Recovery(FixtureHandler):
            def reply(self, body):
                messages = body["messages"]
                if len(messages) == 2:
                    wire = _call(1, "git_log")
                else:
                    data = parse_object(messages[-1]["content"])
                    if data.get("error") == "permission_denied":
                        wire = _call(2, "get_project_structure")
                    else:
                        wire = sse(chunk({"content": data["data"]["paths"][0]}),
                                   chunk({}, "stop"), chunk(usage=USAGE))
                return "text/event-stream", wire

        with MockBackend(Recovery) as backend:
            result = run(backend, self.registry, "inspect")
        self.assertEqual(result.answer, "example.txt")
        self.assertEqual([item.status for item in result.trace], ["permission_denied", "ok"])

    def test_scripted_agent_with_real_git_data(self):
        report = run_scenario()
        self.assertTrue(report["verified"])
        self.assertFalse(report["model_loaded"])
        self.assertEqual(report["steps"], 5)
        self.assertRegex(report["answer"], r"^config/jobs\.toml:2 \| workers 2 -> [3-9]$")
        self.assertEqual([row["tool"] for row in report["tools"]],
                         ["git_status", "search_text", "read_file", "git_diff"])

    def test_stop_with_wrong_answer_is_not_verified(self):
        with patch("astra.scenario.transcript",
                   return_value=sse(chunk({"content": "guess"}), chunk({}, "stop"),
                                    chunk(usage=USAGE))):
            with self.assertRaisesRegex(AstraError, "answer_mismatch"):
                run_scenario()

    def test_correct_guess_without_tools_is_not_verified(self):
        project = Project({"config/jobs.toml": "[jobs]\nworkers = 8\n"}, {})
        guessed = sse(chunk({"content": "config/jobs.toml:2 | workers 2 -> 8"}),
                      chunk({}, "stop"), chunk(usage=USAGE))
        with patch("astra.scenario.sample_project", return_value=project), \
             patch("astra.scenario.transcript", return_value=guessed):
            with self.assertRaisesRegex(AstraError, "trajectory_mismatch"):
                run_scenario()
