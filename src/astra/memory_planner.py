"""Explicit off/read/learn modes for the read-only synthetic planner."""
from time import perf_counter

from .experience_extractor import extract
from .experience_selector import Selector
from .memory_policy import record
from .memory_profiler import span
from .memory_retrieval import Advice, preflight, retrieve
from .memory_store import ROOT, STORAGE_ERRORS, connect, database
from .planning_engine import execute
from .protocol import require
from .task_understanding import understand


def lookup(root, engine, query, project, policy):
    if policy == "off":
        return Advice(), "OFF"
    if policy == "stateless":
        return preflight(), "STATELESS"
    try:
        if not database(root).exists():
            return Advice(), "EMPTY"
        with connect(root) as db:
            return retrieve(db, engine, understand(query), project, policy), "READY"
    except STORAGE_ERRORS:
        return Advice(), "UNAVAILABLE"


def experience_run(engine, query, project, *, mode, root=ROOT, policy="general",
                   planner="adaptive", cap=12):
    require(mode in ("off", "read", "learn")
            and policy in ("general", "exact", "stateless", "route", "hybrid")
            and not (mode == "learn" and policy == "stateless"),
            "invalid_memory_mode")
    goal = understand(query)
    permitted = planner == "adaptive" and goal.intent not in ("unsafe", "unknown")
    lazy = permitted and mode != "off" and policy in ("route", "hybrid")
    if lazy:
        advice = Selector(goal, cap, policy, lambda: lookup(root, engine, query, project, "route"))
        report = execute(engine, query, planner, cap, advice=advice)
        status, read_ms = advice.state, advice.read_ms
    else:
        start = perf_counter()
        advice, status = lookup(root, engine, query, project, policy if permitted and mode != "off" else "off")
        read_ms = (perf_counter()-start)*1000
        report = execute(engine, query, planner, cap, advice=advice if advice.hints else None)
    stored, write_ms = False, 0
    if permitted and mode == "learn" and status in ("EMPTY", "READY"):
        start = perf_counter()
        try:
            with span("extraction"):
                episode = extract(engine, query, project, report, applied=advice.applied)
            with connect(root, write=True, create=True) as db:
                stored = record(db, episode)
        except STORAGE_ERRORS:
            stored, status = False, "WRITE_SKIPPED"
        write_ms = (perf_counter()-start)*1000
    report["memory"] = {"mode": mode, "policy": policy, "state": status,
                        "stored": stored, **advice.summary(), "read_ms": round(read_ms, 3),
                        "write_ms": round(write_ms, 3)}
    if lazy:
        report["memory"].update(strategy=policy, evidence_reverified=report["verified"])
    return report
