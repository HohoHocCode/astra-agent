"""Windows CPU process scenarios. Every new attempt owns a new job and credentials."""
from __future__ import annotations

from .agent import run
from .coding import LIMITS, TASKS as CODING_TASKS, run_coding
from .demo import run_demo
from .editing import EditRegistry
from .fixture import Project, sample_project
from .process_backend import ProcessBackend
from .protocol import MODEL, AstraError, require
from .scenario import GRANTS, TASK, verify_scenario
from .tools import Registry

TASKS = {
    "S16": "separate_process", "S17": "verified_startup", "S18": "json_sse",
    "S19": "agent", "S20": "coding", "S21": "startup_timeout",
    "S22": "crash_recovery", "S23": "interrupted", "S24": "cancel", "S25": "reliability",
}
OPERATIONS = {"check": "S17", "demo": "S19", "coding": "S20", "reliability": "S25"}


def _record(worker, sessions):
    evidence = worker.metrics
    require(worker.events[-1] == "closed" and evidence["cleanup_verified"]
            and evidence.get("remaining_workers") == 0 and evidence["worker_listener_released"],
            "cleanup_unverified")
    sessions.append({**evidence, "events": worker.events.copy()})


def _check(sessions):
    with ProcessBackend() as worker:
        require(worker.events == ["idle", "preflight", "starting", "verifying", "ready"],
                "startup_sequence")
        require(worker.models() == (MODEL,) and worker.health()["loaded"], "startup_check")
    _record(worker, sessions)
    require(worker.metrics["separate_process"] and worker.metrics["worker_job_peak_mib"] > 0,
            "worker_identity")


def _investigate(sessions, *, crash_first=False):
    project = sample_project()
    for attempt in range(2):
        profile = "crash" if crash_first and not attempt else "agent"
        worker = ProcessBackend(profile)
        try:
            with worker:
                result = run(worker, Registry(project, GRANTS), TASK)
        except AstraError as error:
            _record(worker, sessions)
            # A fresh read-only investigation is the only automatic restart.
            # Exit 17 is the worker's explicit, pre-response crash signal.
            if (attempt == 0 and worker.metrics["exit_code"] == 17
                    and not worker.metrics["forced_stop"] and "running" in worker.events
                    and error.code in ("worker_exited", "transport")):
                continue
            raise
        _record(worker, sessions)
        report = verify_scenario(project, result)
        return {"answer": report["answer"], "steps": result.steps, "calls": len(result.trace),
                "peak_request_bytes": result.context.max_request_bytes,
                "tools": [event.tool for event in result.trace]}
    raise AstraError("recovery_exhausted")


class _ObservedRegistry(Registry):
    def __init__(self):
        super().__init__(Project({}, {}), frozenset({"get_project_structure"}))
        self.dispatches = 0

    def dispatch(self, call):
        self.dispatches += 1
        return super().dispatch(call)


class _CancelOnText(ProcessBackend):
    def stream(self, request, on_text):
        def interrupt(fragment):
            self.cancel()
        return super().stream(request, interrupt)


def _fault(key, sessions):
    if key == "S21":
        worker = ProcessBackend("startup_timeout", startup_timeout=0.5)
        expected = "startup_timeout"
    elif key == "S23":
        worker = ProcessBackend("interrupted")
        registry = _ObservedRegistry()
        expected = "missing_done"
    else:
        worker = _CancelOnText("cancel")
        expected = "cancelled"
    try:
        with worker:
            if key == "S23":
                run(worker, registry, "Read the project structure.")
            elif key == "S24":
                with EditRegistry() as edits:
                    run(worker, edits, CODING_TASKS["S07"], LIMITS)
    except AstraError as error:
        require(error.code == expected, "wrong_failure")
    else:
        raise AstraError("fault_not_detected")
    _record(worker, sessions)
    require(worker.metrics["exit_code"] == 0 and not worker.metrics["forced_stop"],
            "unexpected_worker_exit")
    if key == "S21":
        require("verifying" not in worker.events and worker.port is None, "startup_sequence")
        return {"reason": expected}
    if key == "S23":
        require(registry.dispatches == 0, "unexpected_dispatch")
        return {"reason": expected, "calls": registry.dispatches}
    require(edits.cleaned_up and edits.rollbacks == 1 and len(edits.tests) == 1,
            "rollback_unverified")
    return {"reason": expected, "rollbacks": edits.rollbacks, "fixture_removed": True}


def _exercise(key, sessions):
    if key == "S16":
        with ProcessBackend() as worker:
            require(worker.metrics["separate_process"] and worker.pid is not None,
                    "worker_identity")
            try:
                with ProcessBackend():
                    raise AstraError("second_worker_started")
            except AstraError as error:
                require(error.code == "runtime_busy", "lease_check")
            require(worker.models() == (MODEL,), "lost_session")
        _record(worker, sessions)
        return {"second_worker_refused": True}
    if key in ("S17", "S25"):
        for _ in range(10 if key == "S25" else 1):
            _check(sessions)
        return {}
    if key == "S18":
        worker = ProcessBackend()
        report = run_demo(session=worker)
        _record(worker, sessions)
        require(report["json_sse_match"] and report["fixture_round_trip"], "round_trip")
        return {"json_sse_match": True, "fixture_round_trip": True}
    if key in ("S19", "S22"):
        result = _investigate(sessions, crash_first=key == "S22")
        if key == "S22":
            require(len(sessions) == 2 and sessions[0]["exit_code"] == 17
                    and sessions[1]["exit_code"] == 0, "crash_recovery_missing")
        return result
    if key == "S20":
        worker = ProcessBackend("coding")
        report = run_coding(session=worker)
        _record(worker, sessions)
        return {name: report[name] for name in ("steps", "calls", "tools", "tests", "diff",
                                                "fixture_removed", "peak_request_bytes")}
    return _fault(key, sessions)


def exercise(key):
    require(key in TASKS, "unknown_task")
    sessions = []
    result = _exercise(key, sessions)
    counts = {"S25": (10,), "S22": (2,), "S19": (1, 2)}
    require(len(sessions) in counts.get(key, (1,)), "unexpected_session_count")
    return {"mode": "scripted-process", "model_loaded": False, "live_launch_permitted": False,
            "case": key, "verified": True, "sessions": sessions, "cycles": len(sessions),
            "restarts": len(sessions) - 1 if key in ("S19", "S22") else 0, "cleanup_verified": True,
            "remaining_workers": max(s["remaining_workers"] for s in sessions), **result}


def run_runtime(operation):
    require(operation in OPERATIONS, "unknown_operation")
    return exercise(OPERATIONS[operation])


def bench_row(key):
    report = exercise(key)
    sessions = report["sessions"]
    row = {"kind": "runtime", "statuses": [report.get("reason", TASKS[key])],
           "steps": report.get("steps", sum(len(s["events"]) for s in sessions)),
           "calls": report.get("calls", 0), "peak_request_bytes": report.get("peak_request_bytes"),
           "worker_job_peak_mib": max(s["worker_job_peak_mib"] for s in sessions)}
    for name in ("cycles", "restarts", "cleanup_verified", "remaining_workers", "rollbacks",
                 "fixture_removed", "tests", "json_sse_match", "fixture_round_trip",
                 "second_worker_refused"):
        if name in report:
            row[name] = report[name]
    return row
