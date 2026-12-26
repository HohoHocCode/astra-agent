"""Scripted editing through the same streaming loop as the read-only demos."""
from __future__ import annotations

from dataclasses import dataclass

from . import _calc_suite as suite
from .agent import Limits, Run, run
from .editing import EditRegistry, FILE, GRANTS, SUITE
from .mock import FixtureHandler, MockBackend, USAGE, chunk, sse
from .protocol import MODEL, parse_object, require
from .scenario import _call

LIMITS = Limits(steps=7, calls=6, errors=1, seconds=20, generated_tokens=512)
TASKS = {
    "S07": "Repair combine so it adds both inputs. Verify the change with tests.",
    "S08": "Try multiplication for combine. Check for automatic recovery if tests fail.",
    "S09": "Verify that previewing a file outside the fixture is refused.",
    "S10": "Check single-use patch IDs, then explicitly restore the file.",
    "S11": "Check that only the combine suite is available, then run it.",
}


@dataclass(frozen=True)
class Expectation:
    tools: tuple[str, ...]
    answer: str
    # Status for each expected denial, indexed from the first tool turn.
    denial: tuple[int, str] | None = None
    # (number of passing tests, automatic recovery)
    tests: tuple[tuple[int, bool], ...] = ()
    rollbacks: int = 0
    final: bytes = suite.ORIGINAL


REPAIR = ("read_file", "run_tests", "preview_patch", "apply_patch", "run_tests", "read_file")
EXPECTED = {
    "S07": Expectation(REPAIR, "repaired", tests=((2, False), (4, False)), final=suite.ADDITION),
    "S08": Expectation(REPAIR, "restored", tests=((2, False), (1, True)), rollbacks=1),
    "S09": Expectation(("read_file", "preview_patch", "read_file"), "path refused",
                       (2, "path_not_available")),
    "S10": Expectation(("read_file", "preview_patch", "apply_patch", "apply_patch",
                        "rollback", "read_file"), "replay refused", (4, "invalid_patch"),
                       rollbacks=1),
    "S11": Expectation(("run_tests", "run_tests"), "suite refused", (1, "suite_denied"),
                       tests=((2, False),)),
}


def _finish(answer: str) -> bytes:
    return sse(chunk({"content": answer}), chunk({}, "stop"), chunk(usage=USAGE))


def _script(key: str, results: list[dict]) -> bytes:
    """Choose arguments using only the task and completed tool messages."""
    step = len(results) + 1

    def data(number: int) -> dict:
        result = results[number - 1]
        require(result.get("ok") is True and not result["truncated"], "missing_evidence")
        return result["data"]

    def read() -> bytes:
        return _call(step, "read_file", path=FILE, start=2, end=2)

    if key == "S11":
        if step == 1:
            return _call(step, "run_tests", suite_name="unlisted")
        require(results[0].get("error") == "suite_denied", "denial_missing")
        if step == 2:
            return _call(step, "run_tests", suite_name=SUITE)
        require(data(2)["passed"] < data(2)["total"], "unexpected_baseline")
        return _finish("suite refused")

    if step == 1:
        return read()
    original = data(1)["lines"][0]
    replacement = original.replace(" - ", " * " if key == "S08" else " + ")
    preview = 2 if key in ("S09", "S10") else 3
    if step < preview:
        return _call(step, "run_tests", suite_name=SUITE)
    if step == preview:
        if preview == 3:
            require(data(2)["passed"] < data(2)["total"], "unexpected_baseline")
        return _call(step, "preview_patch", path="../calc.py" if key == "S09" else FILE,
                     expected=original, replacement=replacement)
    if key == "S09":
        require(results[1].get("error") == "path_not_available", "denial_missing")
        if step == 3:
            return read()
        require(data(3)["lines"] == [original], "unexpected_edit")
        return _finish("path refused")

    plan = data(preview)
    require(plan["diff"].splitlines() == [
        "--- a/calc.py", "+++ b/calc.py", "@@ -1,2 +1,2 @@", " def combine(a, b):",
        "-" + original, "+" + replacement,
    ], "unexpected_diff")
    if step == preview + 1 or (key == "S10" and step == 4):
        return _call(step, "apply_patch", patch_id=plan["patch_id"])
    require(data(preview + 1)["applied"] is True, "apply_failed")
    if key == "S10":
        require(results[3].get("error") == "invalid_patch", "denial_missing")
        if step == 5:
            return _call(step, "rollback")
        require(data(5)["restored"], "rollback_failed")
        answer = "replay refused"
    else:
        if step == 5:
            return _call(step, "run_tests", suite_name=SUITE)
        report = data(5)
        answer = "repaired" if report["passed"] == report["total"] else "restored"
    if step == 6:
        return read()
    expected = replacement if answer == "repaired" else original
    require(data(6)["lines"] == [expected], "wrong_final_line")
    return _finish(answer)


def _handler(key: str) -> type[FixtureHandler]:
    class CodingHandler(FixtureHandler):
        def reply(self, body):
            require(body.get("model") == MODEL and body.get("stream") is True, "wire")
            require({item["function"]["name"] for item in body["tools"]} == GRANTS, "wrong_grants")
            history = body["messages"]
            require(history[1]["content"] == TASKS[key], "wrong_task")
            results = []
            for msg in history:
                if msg["role"] == "tool":
                    require(msg["tool_call_id"] == f"step_{len(results) + 1}", "result_id")
                    results.append(parse_object(msg["content"]))
            return "text/event-stream", _script(key, results)

    return CodingHandler


def verify(key: str, tools: EditRegistry, result: Run) -> None:
    spec = EXPECTED[key]
    denied = dict([spec.denial] if spec.denial else [])
    expected = [(i, name, denied.get(i, "ok"), False) for i, name in enumerate(spec.tools, 1)]
    actual = [(r.step, r.tool, r.status, r.reused) for r in result.trace]
    require(actual == expected and result.steps == len(expected) + 1, "trajectory_mismatch")
    require(result.answer == spec.answer, "answer_mismatch")
    require(tools.tests == [{"passed": n, "total": 4, "restored": restored}
                            for n, restored in spec.tests], "suite_mismatch")
    require(tools.rollbacks == spec.rollbacks and tools.snapshot() == spec.final, "disk_mismatch")


def run_coding(key: str = "S07", *, session=None) -> dict:
    require(key in TASKS, "unknown_task")
    with EditRegistry() as tools:
        with (session if session is not None else MockBackend(_handler(key))) as backend:
            result = run(backend, tools, TASKS[key], LIMITS)
        verify(key, tools, result)
        report = {"mode": "scripted-coding", "model_loaded": False, "id": key,
                  "verified": True, "steps": result.steps, "calls": len(result.trace),
                  "tools": [row.tool for row in result.trace],
                  "statuses": [row.status for row in result.trace],
                  "peak_request_bytes": result.context.max_request_bytes,
                  "diff": tools.diff, "tests": tools.tests, "outcome": result.answer,
                  "rollbacks_before_cleanup": tools.rollbacks}
    require(tools.cleaned_up, "cleanup_failed")
    return {**report, "fixture_removed": True}
