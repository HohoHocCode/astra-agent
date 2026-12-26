"""Controlled failures. No exhaustion, deletion of unknown files or arbitrary commands."""
from pathlib import Path
from subprocess import TimeoutExpired
from unittest.mock import Mock, patch

from . import sandbox_runner, sandbox_transport
from .experiment_registry import admit, require_candidate
from .protocol import AstraError, require
from .regression_detection import compare
from .sandbox_fixture import sample
from .sandbox_grader import grade
from .sandbox_workspace import Sandbox


def _expect(code, action):
    try:
        action()
    except AstraError as error:
        require(error.code == code, "unexpected_drill_outcome")
        return
    raise AstraError("missed_sandbox_fault")


def drills(sanity):
    events = []

    def passed(name, mode="injected"):
        events.append({"id": f"F{len(events)+1:02}", "test": name, "mode": mode, "passed": True})

    _expect("unknown_candidate", lambda: require_candidate("external"))
    passed("unregistered_candidate")
    _expect("baseline_mismatch", lambda: admit(revision="wrong"))
    passed("wrong_baseline")
    _expect("missing_source", lambda: sandbox_transport._load("absent_sandbox_source"))
    passed("missing_source")
    require(sanity["negative_verdict"] == "REGRESSION" and sanity["lost_correct"],
            "regression_not_detected")
    passed("regression_detected", "executed")
    with Sandbox(*sandbox_transport.material()) as box:
        jobs = [(sample("X05"), 4, "hybrid")]
        ((row, _),) = sandbox_transport.batch(box, jobs, None)
        row["report"]["calls"] = 5
        _expect("planning_bounds", lambda: grade("X05", 4, 0, "hybrid", row))
        passed("budget_exceeded")
        for error, code in ((TimeoutExpired("worker", 40), "sandbox_timeout"),
                            (MemoryError(), "sandbox_memory_limit")):
            child = Mock()
            child.communicate.side_effect = error
            _expect(code, lambda: sandbox_transport._communicate(child, b""))
            passed(code, "simulated")
        original = sandbox_transport._communicate
        # A real child receives an empty packet and exits before executing code.
        with patch.object(sandbox_transport, "_communicate",
                          side_effect=lambda child, data: original(child, b"")):
            _expect("sandbox_worker_failed", lambda: sandbox_transport.batch(box, jobs, None))
        passed("nonzero_worker_exit", "executed")
        _expect("incomplete_trial", lambda: compare([], ("X05",)))
        passed("incomplete_grid")
        grader = box.evaluation / "sandbox_labels.py"
        data = grader.read_bytes()
        try:
            grader.write_bytes(data + b" ")
            _expect("sandbox_fingerprint", box.verify)
        finally:
            grader.write_bytes(data)
        passed("modified_oracle")
    require(box.cleanup_verified, "sandbox_cleanup")

    checked = []
    real_batch = sandbox_transport.batch

    def interrupt(workspace, jobs, policy):
        if policy is None:
            checked.append(workspace)
            return real_batch(workspace, jobs, policy)
        raise AstraError("drill_interrupt")

    with patch.object(sandbox_runner, "batch", side_effect=interrupt):
        _expect("drill_interrupt", lambda: sandbox_runner._trial(("X01", "X05"), "NO_OP"))
    require(len(checked) == 1 and checked[0].cleanup_verified
            and checked[0].rollback_verified, "interruption_leak")
    passed("interrupted_between_arms")
    for phase in ("rollback", "cleanup", "repeat", "resume"):
        with Sandbox({"worker.py": b"original"}, {"extra.py": b"trial"},
                     {"expected.json": b"{}"}) as box:
            if phase == "repeat":
                require(box.rollback() and box.rollback() and box.verify(), "repeat_failed")
            else:
                if phase != "rollback":
                    box.rollback()
                operation = box.rollback if phase == "rollback" else box.cleanup
                if phase == "resume":
                    unlink = Path.unlink

                    def interrupted(path):
                        unlink(path)
                        raise PermissionError()
                    fault = interrupted
                else:
                    fault = PermissionError()
                with patch.object(Path, "unlink", autospec=True, side_effect=fault):
                    _expect("sandbox_rollback" if phase == "rollback" else "sandbox_cleanup",
                            operation)
                require(not box.cleanup_verified and box.resume(), "resume_failed")
        require(box.cleanup_verified and box.rollback_verified, "drill_leak")
        passed(phase, "executed" if phase == "repeat" else "injected")
    require(len(events) == 15, "incomplete_drills")
    return {"drills": events, "passed": len(events), "rollback_verified": True,
            "cleanup_verified": True}
