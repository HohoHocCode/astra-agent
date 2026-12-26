"""A scripted analyst on the loopback service. All findings must come from tool results."""
import re
import tomllib
from dataclasses import asdict

from .agent import Run, run
from .fixture import Project, sample_project
from .mock import USAGE, FixtureHandler, MockBackend, chunk, sse
from .protocol import MODEL, encode, parse_object, require
from .tools import Registry

GRANTS = frozenset({"git_status", "read_file", "git_diff", "search_text"})
TASK = "Which tracked worker configuration changed? Report path, line, old and new counts."


def _call(index: int, name: str, **args) -> bytes:
    # Split arguments across events to exercise the same parser as a provider stream.
    raw = encode(args).decode()
    split = len(raw) // 2
    first = {"index": 0, "type": "function", "id": f"step_{index}",
             "function": {"name": name, "arguments": raw[:split]}}
    second = {"index": 0, "function": {"arguments": raw[split:]}}
    return sse(chunk({"tool_calls": [first]}), chunk({"tool_calls": [second]}),
               chunk({}, "tool_calls"), chunk(usage=USAGE))


def _result(messages: list, index: int) -> dict:
    reply = messages[2 * index + 1]
    require(reply["role"] == "tool" and reply["tool_call_id"] == f"step_{index}", "history")
    outcome = parse_object(reply["content"])
    require(outcome.get("ok") is True and not outcome["truncated"], "missing_evidence")
    return outcome["data"]


def transcript(body: dict) -> bytes:
    require(body.get("stream") is True and body.get("model") == MODEL, "wrong_request")
    require({tool["function"]["name"] for tool in body["tools"]} == GRANTS, "wrong_grants")
    history = body["messages"]
    require(len(history) in (2, 4, 6, 8, 10), "history")
    if len(history) == 2:
        return _call(1, "git_status")
    changed = _result(history, 1)["output"]
    require(changed.startswith(" M "), "no_changed_file")
    path = changed[3:]
    if len(history) == 4:
        return _call(2, "search_text", query="workers =")
    matches = [hit for hit in _result(history, 2)["matches"] if hit["path"] == path]
    require(len(matches) == 1, "ambiguous_setting")
    number = matches[0]["line"]
    if len(history) == 6:
        return _call(3, "read_file", path=path, start=number, end=number)
    line = _result(history, 3)["lines"][0]
    require(line == matches[0]["text"], "inconsistent_evidence")
    if len(history) == 8:
        return _call(4, "git_diff")
    patch = _result(history, 4)["output"]
    before = re.findall(r"^-workers = (\d+)$", patch, flags=re.MULTILINE)
    require(len(before) == 1 and "+" + line in patch.splitlines(), "inconsistent_patch")
    answer = f"{path}:{number} | workers {before[0]} -> {tomllib.loads(line)['workers']}"
    return sse(chunk({"content": answer}), chunk({}, "stop"), chunk(usage=USAGE))


class AnalystHandler(FixtureHandler):
    def reply(self, body: dict) -> tuple[str, bytes]:
        return "text/event-stream", transcript(body)


def run_scenario() -> dict:
    project = sample_project()
    registry = Registry(project, GRANTS)
    with MockBackend(AnalystHandler) as backend:
        result = run(backend, registry, TASK)
    return verify_scenario(project, result)


def verify_scenario(project: Project, result: Run) -> dict:
    # The verifier can read the prepared fixture directly. The responder never receives it.
    current = tomllib.loads(project.files["config/jobs.toml"])["jobs"]["workers"]
    require(result.answer == f"config/jobs.toml:2 | workers 2 -> {current}", "answer_mismatch")
    expected = ["git_status", "search_text", "read_file", "git_diff"]
    require(result.steps == 5 and
            [(entry.step, entry.tool, entry.status) for entry in result.trace] ==
            [(i, tool, "ok") for i, tool in enumerate(expected, 1)], "trajectory_mismatch")
    return {"mode": "scripted-agent", "model_loaded": False, "verified": True,
            "steps": result.steps, "tools": [asdict(item) for item in result.trace],
            "answer": result.answer, "usage_source": "synthetic",
            "prompt_tokens": result.prompt_tokens, "generated_tokens": result.generated_tokens,
            "context": asdict(result.context)}
