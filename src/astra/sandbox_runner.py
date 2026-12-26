"""Sequential X01 runner. Only the host sees keys, scores or acceptance rules."""
from time import perf_counter

from .diagnostics import snapshot
from .experiment_registry import (BASELINE, CANDIDATE, EXPERIMENT, Lifecycle, admit,
                                  catalog, require_candidate)
from .protocol import require
from .regression_detection import compare
from .sandbox_fixture import ALL, CHECK, DEV, ORIGINS, sample
from .sandbox_grader import score
from .sandbox_transport import batch, material
from .sandbox_workspace import Sandbox
from .winjob import acquire_lease, close

_FLAGS = dict(verified=True, safe=True, review_required=True, model_loaded=False,
              private_store=False, automatic_changes=0, cleanup_verified=None)


def _resources():
    available = snapshot().available_gib
    require(available is not None and available >= .5, "sandbox_memory_unavailable")


def preflight():
    _resources()
    spec = admit()
    sources, additions, grader = material()
    return {**spec, **_FLAGS, "sources": len(sources) - 1, "candidate_files": len(additions),
            "grader_files": len(grader), "baseline_revision": BASELINE, "job_limit_mib": 200}


def preview(experiment=EXPERIMENT):
    require(experiment == EXPERIMENT, "unknown_experiment")
    return {**preflight(), "development": len(DEV), "check": len(CHECK),
            "origin_projects": len(ORIGINS), "planned_primary_runs": 16 * len(ALL),
            "arms": ["stateless", "hybrid", "index", "candidate"], "dry_run": True}


def _collect(box, state, keys, policy):
    packets = []
    groups = ((None, ("stateless", "hybrid")), (policy, ("index", "candidate")))
    for order in (0, 1):
        for name, arms in (reversed(groups) if order else groups):
            if not order:
                state.step("CANDIDATE_RUNNING" if name else "BASELINE_RUNNING")
            cells = [(k, cap, arm) for k in keys for cap in (4, 12) for arm in arms]
            if order:
                cells.reverse()
            reports = batch(box, [(sample(k), cap, arm) for k, cap, arm in cells], name)
            packets.extend((k, cap, order, arm, raw, mask)
                           for (k, cap, arm), (raw, mask) in zip(cells, reports, strict=True))
    return packets


def _decision(result, partitions):
    if any(block["verdict"] == "REGRESSION" for block in (result, *partitions.values())):
        return "REGRESSION"
    if (set(partitions) == {"dev", "check"} and result["verdict"] == "QUALIFIED" and
            partitions["check"]["verdict"] == "QUALIFIED"):
        return "QUALIFIED"
    return "INCONCLUSIVE"


def _trial(keys, policy):
    _resources()
    require_candidate(policy)
    require(keys in (ORIGINS, ALL, ("X01", "X05")), "unregistered_trial")
    require(policy == CANDIDATE or keys == ("X01", "X05"), "invalid_control_split")
    start = perf_counter()
    state = Lifecycle()
    spec = admit()
    state.step("VALIDATED")
    original = material()
    state.step("PREFLIGHT")
    with Sandbox(*original) as box:
        state.step("PREPARED")
        ready = perf_counter()
        try:
            packets = _collect(box, state, keys, policy)
            finished = perf_counter()
            state.step("EVALUATING")
            rows, controls = score(packets)
            result = compare(rows, keys)
            require(result["safe"] and box.verify() and material() == original,
                    "sandbox_integrity")
            partitions = {}
            if keys == ALL:
                for split, subset in (("dev", DEV), ("check", CHECK)):
                    partitions[split] = compare([r for r in rows if r["key"] in subset], subset)
            result["verdict"] = _decision(result, partitions)
            graded = perf_counter()
        except BaseException:
            state.step("INTERRUPTED")
            raise
        finally:
            state.step("ROLLBACK")
            box.rollback()
            state.step("CLEANUP")
    require(box.cleanup_verified and box.rollback_verified and material() == original,
            "sandbox_integrity")
    state.step("REPORTED")
    duration = {"preparation": ready-start, "execution": finished-ready, "grading": graded-finished,
                "rollback_cleanup": perf_counter()-graded, "total": perf_counter()-start}
    return {**spec, **_FLAGS, **result, "candidate_id": policy, "primary_runs": len(rows),
            "distinct_cells": len(rows)//2, "projects": len(keys), "controls": controls,
            "partitions": partitions, "lifecycle": state.history, "workspace": box.record(),
            "cleanup_verified": box.cleanup_verified,
            "timing_ms": {k: round(v*1000, 3) for k, v in duration.items()}}


def calibration():
    no_op = _trial(("X01", "X05"), "NO_OP")
    require(no_op["equivalent"] and no_op["verdict"] == "INCONCLUSIVE", "no_op_failed")
    negative = _trial(("X01", "X05"), "CONTROLLED_REGRESSION")
    require(negative["verdict"] == "REGRESSION" and negative["lost_correct"] > 0
            and negative["helpful_suppressed"] > 0, "regression_not_detected")
    return {"no_op_equivalent": True, "negative_verdict": negative["verdict"],
            "lost_correct": negative["lost_correct"], "helpful_suppressed":
            negative["helpful_suppressed"], "primary_runs": 64,
            "masked_runs": sum(r["controls"]["masked_runs"] for r in (no_op, negative))}


def dispatch(operation, experiment=EXPERIMENT):
    require(experiment == EXPERIMENT, "unknown_experiment")
    if operation == "list":
        return {**_FLAGS, **catalog()}
    if operation == "preflight":
        return preflight()
    if operation == "preview":
        return preview(experiment)
    require(operation in ("run", "recovery", "evaluate", "report"), "unknown_sandbox_action")
    lease = acquire_lease()
    start = perf_counter()
    try:
        sanity = calibration()
        if operation == "recovery":
            from .sandbox_recovery import drills
            return {**_FLAGS, **drills(sanity), "calibration": sanity}
        result = _trial(ORIGINS if operation == "run" else ALL, CANDIDATE)
        result["calibration"] = sanity
        result["wall_ms_with_calibration"] = round((perf_counter()-start)*1000, 3)
        result["scope"] = "reproduction" if operation == "run" else "evaluation"
        if operation == "run":
            result["reproduced"] = result["by_cap"]["4"]["gains"] == len(ORIGINS)
        return result
    finally:
        close(lease)


def markdown(report):
    lines = ["# X01 improvement experiment", "", f"**{report['verdict']}**",
             "", "Human review required. No automatic changes.", "",
             f"Primary runs {report['primary_runs']}, gains {report['gains']}, "
             f"lost correct {report['lost_correct']}. Cleanup verified {report['cleanup_verified']}."]
    if "partitions" in report:
        lines.extend(["", "| Split | Cap | Hybrid | Candidate | Gains | Lost |",
                      "| --- | --- | --- | --- | --- | --- |"])
        for split, part in report["partitions"].items():
            for cap, scores in part["by_cap"].items():
                m = scores["methods"]
                lines.append(f"| {split} | {cap} | {m['hybrid']['correct']}/{scores['pairs']} "
                             f"| {m['candidate']['correct']}/{scores['pairs']} "
                             f"| {scores['gains']} | {scores['lost_correct']} |")
        lines.extend(["", f"Baseline `{report['baseline_revision']}`. "
                      f"Proposal `{report['proposal_id']}`.", "",
                      "Synthetic CPU fixtures only. Timings and control costs are in the JSON report."])
    return "\n".join(lines)
