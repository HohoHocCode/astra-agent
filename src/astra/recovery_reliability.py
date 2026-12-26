"""Offline fault drills for the instrumented planner and its host-side checks."""
from collections import Counter
from copy import deepcopy
from dataclasses import replace
from unittest.mock import patch

from . import recovery_controller
from .evidence import PlanningTools
from .plan_schema import MAX_ATTEMPTS, MAX_REVISIONS, MAX_STEPS
from .protocol import AstraError, require
from .recovery_feasibility import simulate
from .recovery_worker import _batch, _trial
from .relevance import Search
from .repository_index import RepositoryIndex
from .sandbox_grader import grade_input
from .sandbox_transport import _match
from .sandbox_workspace import Sandbox
from .task_decomposer import decompose
from .task_understanding import understand


_COUNTS = {"limits": 4, "loops": 3, "evidence": 4, "simulation": 3, "pairing": 3,
           "workspace": 3}
_QUERY = "Trace calls from `submit` to `deliver`."
_SOURCE = """def submit(item):
    return audit(item), send(item)

def audit(item):
    return item['code']

def send(item):
    return deliver(item['address'])

def deliver(address):
    return {'to': address}
"""


def _data(source=_SOURCE):
    return dict(project="dispatch_drill", query=_QUERY, order=0,
                files={"src/drill/mail.py": source})


def _event(events, group, name, outcome):
    events.append(dict(group=group, name=name, observed=outcome, passed=True))


def _reject(events, group, name, expected, action):
    try:
        action()
    except AstraError as exc:
        require(exc.code == expected, "unexpected_recovery_error")
        _event(events, group, name, exc.code)
        return
    raise AstraError("recovery_fault_accepted")


def _limits(events):
    trial = _trial(_data(), 4, "adaptive")
    report = trial["report"]
    require(report["status"] == "budget_exhausted" and report["calls"] == 4
            and not report["verified"] and trial["diagnosis"]["failure_reason"] == "CALL_LIMIT",
            "recovery_call_limit")
    _event(events, "limits", "last_call", "CALL_LIMIT")

    plan = decompose(understand(_QUERY))
    state = {s.id: "COMPLETED" if i < 3 else "FAILED" if i == 3 else "PENDING"
             for i, s in enumerate(plan.steps)}
    live = [s.id for s in plan.steps[2:4]]
    origin = plan.steps[3]
    for name, attempts, revisions, used, blocker in (
            ("attempts", MAX_ATTEMPTS, 1, len(plan.steps)+1, "ATTEMPT_LIMIT"),
            ("revisions", 1, MAX_REVISIONS, len(plan.steps)+2, "REVISION_LIMIT"),
            ("steps", 1, 1, MAX_STEPS, "STEP_LIMIT")):
        step = replace(origin, attempt=attempts)
        current = replace(plan, steps=tuple(step if s == origin else s for s in plan.steps))
        result = simulate(current, state, step, used, revisions, 8, 2, live)
        require(not result["feasible"] and result["blocker"] == blocker
                and result["retained"] == live and not result["replaced"],
                "recovery_limit_ignored")
        _event(events, "limits", name, result["blocker"])


def _loops(events):
    for name, source, expected in (
            ("self_call", "def submit(n): return submit(n-1) if n else n\n", 1),
            ("mutual_calls", "def submit(n): return defer(n)\n"
             "def defer(n): return submit(n-1) if n else n\n", 2)):
        data = _data(source + "def deliver(n): return n\n")
        report = _trial(data, 12, "adaptive")["report"]
        reads = [o["arguments"]["ref"] for o in report["observations"]
                 if o["action"] in ("read_scope", "read_symbol")]
        require(report["status"] == "insufficient_evidence" and not report["verified"]
                and not report["chain"] and not report["revisions"]
                and len(set(reads)) == len(reads) == expected, "recovery_cycle")
        _event(events, "loops", name, report["status"])

    tools = PlanningTools(Search(RepositoryIndex(_data()["files"])), _QUERY)
    ctrl = recovery_controller.Instrumented(tools, understand(_QUERY), 6, "adaptive")
    # Restore the same pending read after dispatch, preserving its visited signature.
    for step in ctrl.plan.steps[:2]:
        ctrl.state[step.id] = "COMPLETED"
    ctrl.options[0] = ["drill.mail:submit"]
    ctrl.advance(None)
    ctrl.state[ctrl.current.id] = "PENDING"
    _reject(events, "loops", "replayed_read", "no_progress", lambda: ctrl.advance(None))
    require(ctrl.calls == 1, "recovery_replayed_call")


def _grade(raw, expected):
    return grade_input("drill", 6, 0, "adaptive", raw, _data(), expected)


def _evidence(events, raw, expected):
    def reject(name, code, mutate):
        trial = deepcopy(raw)
        mutate(trial["report"])
        _reject(events, "evidence", name, code, lambda: _grade(trial, expected))

    discarded = next(iter(raw["report"]["changes"][0]["replaced"]))
    reject("stale_snapshot", "invalid_citation",
           lambda r: r["evidence"][0].update(snapshot="0"*64))
    reject("discarded_step", "unread_evidence",
           lambda r: r["evidence"][1].update(step=discarded))
    reject("missing_read", "missing_live_read", lambda r: r["evidence"].pop())
    reject("wrong_call_site", "invalid_trial_proof",
           lambda r: r["links"][0].update(line=0))


def _simulation(events):
    original = recovery_controller.inspect

    def altered(control, step):
        view = original(control, step)
        point = view["points"][-1]
        require(point["retained"] and point["invalidated"], "recovery_drill_setup")
        if fault == "missing_replacement":
            point["replaced"].pop()
        elif fault == "lost_prefix":
            point["retained"].pop()
        else:
            point["retained"].extend(point["invalidated"])
        return view

    # Only the prediction is changed. The actual replacement uses the live replanner.
    for fault in ("missing_replacement", "lost_prefix", "stale_descendant"):
        with patch.object(recovery_controller, "inspect", altered):
            _reject(events, "simulation", fault, "simulation_mismatch",
                    lambda: _trial(_data(), 6, "adaptive"))


def _pairs(events, packet, raw):
    for name, data, cap in (("different_cap", _data(), 12),
                            ("different_order", dict(_data(), order=1), 6)):
        _reject(events, "pairing", name, "trial_identity_mismatch",
                lambda: _match(packet, [(data, cap, "adaptive")]))
    row = _grade(raw, ("completed", [["drill.mail:submit", "drill.mail:deliver"]]))
    require(row["proof_ok"] and not row["correct"], "recovery_wrong_label")
    _event(events, "pairing", "wrong_path_label", "incorrect")


class _Cut(Exception):
    """A one-shot interruption local to one disposable workspace."""


class _InterruptedBox(Sandbox):
    stop_in = None

    def _forget(self, path):
        if self.stop_in and self.record()["status"] == self.stop_in:
            self.stop_in = None
            raise _Cut
        super()._forget(path)


def _workspace(phase):
    box = _InterruptedBox({"base.py": b"value = 1\n"}, {"extra.py": b"value = 2\n"},
                          {"input.json": b"{}"})
    interrupted = False
    try:
        with box:
            require(box.verify() and (box.candidate / "extra.py").is_file(),
                    "recovery_drill_setup")
            if phase == "active":
                raise _Cut
            box.stop_in = phase
            try:
                box.cleanup()
            except _Cut:
                interrupted = True
                require(box.record()["status"] == phase and not box.cleanup_verified
                        and box.rollback_verified == (phase == "cleaning"),
                        "recovery_premature_success")
                if phase == "rolling_back":
                    require(box.rollback() and box.verify() and not box.cleanup_verified
                            and not (box.candidate / "extra.py").exists()
                            and (box.candidate / "base.py").read_bytes()
                            == (box.baseline / "base.py").read_bytes(),
                            "recovery_rollback_failed")
                else:
                    require(box.resume() and box.cleanup_verified, "recovery_resume_failed")
    except _Cut:
        require(phase == "active", "unexpected_recovery_interrupt")
        interrupted = True
    record = box.record()
    require(interrupted and record["status"] == "clean" and not box.root.exists()
            and record["remaining_files"] == record["remaining_directories"] == 0,
            "recovery_cleanup_failed")
    return record


def reliability():
    """Raise on any missing guard, unexpected outcome or incomplete cleanup."""
    events = []
    _limits(events)
    _loops(events)
    jobs = [(_data(), 6, "adaptive")]
    packet = _batch({"policy": None, "jobs": jobs})
    (raw, _), = _match(packet, jobs)
    expected = ("completed", [["drill.mail:submit", "drill.mail:send", "drill.mail:deliver"]])
    require(raw["parity"] and raw["report"]["revisions"] == 1 and _grade(raw, expected)["correct"],
            "recovery_drill_setup")
    _evidence(events, raw, expected)
    _simulation(events)
    _pairs(events, packet, raw)
    records = []
    for phase in ("active", "rolling_back", "cleaning"):
        record = _workspace(phase)
        records.append(record)
        _event(events, "workspace", phase, record["status"])
    rollback = all(r["rollback_verified"] for r in records)
    cleanup = all(r["cleanup_verified"] for r in records)
    require(rollback and cleanup and all(e["passed"] is True for e in events)
            and Counter(e["group"] for e in events) == _COUNTS
            and len({e["name"] for e in events}) == len(events) == 20,
            "incomplete_recovery_drills")
    return dict(drills=len(events), passed=sum(e["passed"] for e in events), cases=events,
                cleanup_verified=cleanup, rollback_verified=rollback, verified=True)
