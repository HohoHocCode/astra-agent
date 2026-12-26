"""Paired Z experiments. Host-only labels, fresh trials and verified rollback."""
from collections import Counter
from time import perf_counter

from .memory_schema import digest
from .protocol import require
from .recovery_decision import evaluate
from .recovery_diagnosis import describe
from .recovery_fixture import ALL, CHECK, DEV, sample
from .recovery_labels import label
from .sandbox_grader import grade_input
from .sandbox_runner import _resources
from .sandbox_transport import _load, material, recovery_batch
from .sandbox_workspace import Sandbox
from .winjob import acquire_lease, close

ARMS = ("adaptive", "shallow", "budget", "index", "r01")
CAPS = (4, 6, 12)
_FLAGS = dict(verified=True, review_required=True, automatic_changes=0, private_store=False,
              model_loaded=False, planner_changed=False, experiment="R01")


def bundle():
    sources, _, grading = material()
    sources["worker.py"] = _load("recovery_worker")
    for name in ("recovery_controller", "recovery_diagnosis", "recovery_feasibility",
                 "search_frontier"):
        sources["src/astra/" + name + ".py"] = _load(name)
    for name in ("recovery_fixture", "recovery_labels", "recovery_check",
                 "recovery_check_labels", "recovery_decision", "recovery_evaluation",
                 "sandbox_transport", "sandbox_workspace"):
        grading[name + ".py"] = _load(name)
    return sources, {"src/astra/recovery_strategies.py": _load("recovery_strategies")}, grading


def overview():
    return dict(_FLAGS, arms=list(ARMS), caps=list(CAPS), development=list(DEV),
                check_projects=len(CHECK), orders=2, planned_trials=len(ALL)*30,
                planned_parity_checks=len(ALL)*3, history="cold", synthetic=True)


def preflight():
    _resources()
    sources, extra, grading = bundle()
    return dict(overview(), job_limit_mib=200, sources=len(sources)-1,
                candidate_files=len(extra), grader_files=len(grading), dry_run=True)


def _grade(key, cap, order, arm, data, raw):
    report, diag, decisions = raw["report"], raw["diagnosis"], raw["decisions"]
    require(raw["parity"] is (arm == "adaptive" and order == 0), "missing_parity_check")
    reason = diag["failure_reason"]
    require(describe(report, reason.lower() if reason else None, decisions) == diag,
            "inconsistent_diagnosis")
    revised = [d for d in decisions if d["revised"]]
    changes = [c for c in report["changes"] if c["reason"] == "insufficient_evidence"]
    require(len(revised) == len(changes) and all(
        d["chosen"] in change["replaced"] for d, change in zip(revised, changes)),
        "invalid_recovery_decision")
    checks = sum(d["checks"] for d in decisions)
    require(checks == raw["index_checks"] and sum("scanned" in d for d in decisions) <= 1
            and all(d["checks"] in (0, 2) and (not d["checks"] or
                     (d["eligible"] and "scanned" in d and arm in ("index", "r01")))
                    and d["changed"] == (d["chosen"] != d["default"])
                    and (not d["changed"] or arm in ("shallow", "budget")
                         or (arm == "r01" and d["checks"] == 2 and d["edges"] == [True, False]))
                    for d in decisions), "invalid_recovery_signal")
    row = grade_input(key, cap, order, arm, raw, data, label(key))
    del row["helpful"], row["applied"]
    row.update(reason=reason, signature=digest(report), context_bytes=raw["context_bytes"],
               evidence_bytes=report["evidence_bytes"])
    return row


def _new_stats():
    return dict(dead_ends=0, opportunities=0, recovered=0, runs_with_dead_end=0, competing=0,
                no_feasible_route=0, unused_options=0, repeated=0, retained=0, discarded=0,
                reasons=Counter(), reroutes=0, max_depth=0, decision_ms=0.0,
                index_checks=0, scanned=0, failed_remaining=0, invalidated_reads=0,
                lockouts=Counter(), depths=Counter(), blocked_points=Counter())


def _count(stats, raw, row):
    diag = raw["diagnosis"]
    for key in ("dead_ends", "opportunities", "retained", "discarded", "competing",
                "no_feasible_route"):
        stats[key] += diag[key]
    stats["index_checks"] += row["index_checks"]
    stats["runs_with_dead_end"] += bool(diag["dead_ends"])
    stats["recovered"] += bool(diag["dead_ends"] and row["correct"] and not row["refusal"])
    stats["repeated"] += row["reason"] == "NO_PROGRESS"
    if row["reason"]:
        stats["reasons"][row["reason"]] += 1
    if not row["correct"]:
        stats["failed_remaining"] += diag["calls_remaining"]
    for d in raw["decisions"]:
        stats["decision_ms"] += d["decision_ms"]
        stats["scanned"] += d.get("scanned", 0)
        if d["lockout"]:
            stats["lockouts"][d["lockout"]] += 1
        used = d["revised"]
        if used:
            stats["reroutes"] += d["changed"]
            stats["max_depth"] = max(stats["max_depth"], d["depth"])
            stats["depths"][str(d["depth"])] += 1
        for point in d["points"]:
            used_here = used and point["step"] == d["chosen"]
            stats["unused_options"] += len(point["alternatives"]) - used_here
            if used_here:
                stats["invalidated_reads"] += len(point["invalidated"])
            if point["blocker"]:
                stats["blocked_points"][point["blocker"]] += 1


def _collect(box, keys):
    rows, signals = [], {}
    stats = {arm: _new_stats() for arm in ARMS}
    for order in (0, 1):
        cells = [(key, cap) for key in keys for cap in CAPS]
        if order:
            cells.reverse()
        for arm in (reversed(ARMS) if order else ARMS):
            _resources()
            jobs = [(dict(sample(key), order=order), cap, arm) for key, cap in cells]
            packets = recovery_batch(box, jobs, arm)
            for (key, cap), (data, _, _), (raw, mask) in zip(cells, jobs, packets, strict=True):
                require(mask is None, "unexpected_mask")
                row = _grade(key, cap, order, arm, data, raw)
                if arm in ("index", "r01"):
                    signal = [(d["scanned"], d["edges"]) for d in raw["decisions"] if "scanned" in d]
                    require(signals.setdefault((key, cap), signal) == signal, "lookup_cost_mismatch")
                rows.append(row)
                if not order:
                    _count(stats[arm], raw, row)
            del packets
    return dict(evaluate(rows, keys), diagnostics=stats, trials=len(rows),
                parity_checks=len(keys)*len(CAPS), projects=len(keys))


def _isolated(action):
    _resources()
    lease = acquire_lease()
    try:
        start = perf_counter()
        original = bundle()
        with Sandbox(*original) as box:
            try:
                result = action(box)
                require(box.verify() and bundle() == original, "recovery_integrity")
            finally:
                box.rollback()
        require(box.cleanup_verified and box.rollback_verified and bundle() == original,
                "recovery_integrity")
        return dict(result, **_FLAGS, workspace=box.record(), rollback_verified=True,
                    cleanup_verified=True, elapsed_ms=round((perf_counter()-start)*1000, 3))
    finally:
        close(lease)


def run(keys):
    require(type(keys) is tuple and keys in (DEV, ALL), "unregistered_recovery_split")
    return _isolated(lambda box: _collect(box, keys))


def explain(key, cap=12):
    require(key in DEV and type(cap) is int and cap in CAPS, "invalid_recovery_view")

    def trace(box):
        data = dict(sample(key), order=0)
        (raw, mask), = recovery_batch(box, [(data, cap, "adaptive")], "adaptive")
        require(mask is None, "unexpected_mask")
        _grade(key, cap, 0, "adaptive", data, raw)
        return dict(raw, key=key, cap=cap)

    return _isolated(trace)
