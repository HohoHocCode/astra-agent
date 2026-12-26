"""Paired CPU workloads on disposable stores. Each trial starts from scratch."""
from math import ceil, fsum
from pathlib import Path
from statistics import median
import tempfile

from .experience_eval import METHODS, probe
from .experience_fixture import DEV, CHECK
from .protocol import require


RATES = (0, 25, 50, 75)
CAP = 12
MEMORY = ("route", "general", "hybrid")
COUNTS = ("correct", "calls", "revisions", "false_completion", "invalid_uses", "lookups", "stored")
ORDERS = tuple(METHODS[i:] + METHODS[:i] for i in range(len(METHODS)))


def _schedule(keys, rate):
    # Four rounds, one visit per project. Rotate the starting slot so each
    # round contains two route tasks and two controls, even at 75% repeats.
    slots = (0, 2, 1, 3)
    distinct = 4 - rate // 25
    schedule = [keys[4 * project + slots[(project + turn % distinct) % 4]]
                for turn in range(4) for project in range(4)]
    require(len(set(schedule)) == 4 * distinct, "invalid_workload_mix")
    return schedule


def _trial(schedule, method):
    rows, seen = [], set()
    with tempfile.TemporaryDirectory(prefix="astra-workload-") as directory:
        root = Path(directory)
        for key in schedule:
            first = key not in seen
            learn = first and method in MEMORY
            result = probe(root, key, method, CAP, learn=learn)
            require(result["model_loaded"] is False and (learn or not result["stored"]),
                    "unexpected_workload_effect")
            rows.append({"first": first, "read_requests": method in MEMORY,
                         "learn_requests": learn,
                         **{k: result[k] for k in (*COUNTS, "ms", "read_ms", "write_ms")}})
            seen.add(key)
    return rows


def _timing(values):
    return {"p50_ms": median(values), "p95_ms": sorted(values)[ceil(.95 * len(values)) - 1]}


def _totals(trials, field):
    return [fsum(row[field] for row in trial) for trial in trials]


def _summary(trials):
    # Logical counts describe one schedule. Clock samples are totals per
    # trial, including the index build and any memory I/O already in probe.ms.
    rows = trials[0]
    counts = {k: sum(row[k] for row in rows) for k in (*COUNTS, "read_requests", "learn_requests")}
    samples = _totals(trials, "ms")
    return {"tasks": len(rows), **counts, "runs_ms": samples, **_timing(samples),
            "read_ms": median(_totals(trials, "read_ms")),
            "write_ms": median(_totals(trials, "write_ms"))}


def _regressions(rows, baseline):
    return sum(b["correct"] and not r["correct"] for r, b in zip(rows, baseline, strict=True))


def _report(trials, baseline):
    rows = trials[0]
    require(all(row[k] == ref[k] for trial in trials[1:]
                for row, ref in zip(trial, rows, strict=True) for k in COUNTS),
            "unstable_workload")
    report = _summary(trials)
    for name, first in (("first", True), ("repeats", False)):
        report[name] = _summary([[r for r in trial if r["first"] == first] for trial in trials])
    pairs = list(zip(rows, baseline[0], strict=True))
    report["regressions"] = _regressions(rows, baseline[0])
    # Pair within the same rotation, before computing the median difference.
    differences = [r - b for r, b in zip(report["runs_ms"], _totals(baseline, "ms"), strict=True)]
    report["vs_stateless"] = {
        "same_correctness": all(r["correct"] == b["correct"] for r, b in pairs),
        "calls": sum(r["calls"] - b["calls"] for r, b in pairs),
        "revisions": sum(r["revisions"] - b["revisions"] for r, b in pairs),
        "paired_ms": differences, **_timing(differences),
    }
    return report


def workload(split="check"):
    """Report observed rates only. Negative paired differences favor the method."""
    require(split in ("dev", "check"), "unknown_split")
    keys = DEV if split == "dev" else CHECK
    reports, comparisons, safe = {}, 0, True
    observed = {method: {"calls_pct": None, "wall_pct": None} for method in METHODS}
    for rate in RATES:
        schedule = _schedule(keys, rate)
        trials = {method: [] for method in METHODS}
        for order in ORDERS:
            for method in order:
                rows = _trial(schedule, method)
                comparisons += len(rows)
                trials[method].append(rows)
        policies = {m: _report(trials[m], trials["stateless"]) for m in METHODS}
        losses = {m: _regressions(trials["hybrid"][0], trials[m][0])
                  for m in ("off", "stateless", "general")}
        reports[str(rate)] = {"schedule": schedule, "policies": policies,
                              "hybrid_regressions": losses}
        safe = safe and not any(losses.values())
        for method, result in policies.items():
            clean = not (result["false_completion"] or result["invalid_uses"])
            safe = safe and clean
            delta = result["vs_stateless"]
            if (not clean or not delta["same_correctness"]
                    or (method == "hybrid" and any(losses.values()))):
                continue
            for metric, key in (("calls", "calls_pct"), ("p50_ms", "wall_pct")):
                if delta[metric] < 0 and observed[method][key] is None:
                    observed[method][key] = rate
    return {"mode": "experience-workload", "split": split, "planner": "adaptive",
            "cap": CAP, "trials": len(ORDERS), "orders": ORDERS, "comparisons": comparisons,
            "verified": True, "safe": safe, "model_loaded": False, "model_score": None,
            "reports": reports, "observed_rates": observed}
