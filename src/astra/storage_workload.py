"""Rotated, paired storage experiment with isolated histories and full-session clocks."""
from contextlib import nullcontext
from math import fsum
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from .experience_eval import probe
from .experience_fixture import CHECK, DEV
from .experience_workload import RATES, _schedule
from .memory_profiler import Profiler, distribution
from .memory_session import MemorySession
from .memory_store import connect, database
from .protocol import require


MODES = ("off", "persistent", "persistent-session", "session")
ARMS = ("stateless", *MODES[1:])
TRIALS = 20
FIELDS = ("calls", "revisions", "lookups", "stored", "correct", "candidate_reordered")
COSTS = ("total_ms", "memory_ms", "read_ms", "write_ms", "commit_ms")


def trial(schedule, storage, *, diagnostics=False):
    require(storage in (*ARMS, "off") and len(schedule) == 16, "invalid_workload")
    policy = storage if storage in ("off", "stateless") else "hybrid"
    seen, rows, counts = set(), [], {}
    with TemporaryDirectory(prefix="astra-storage-") as directory:
        root = Path(directory).resolve(strict=True)
        with Profiler() as prof:
            context = (MemorySession(root, storage) if storage in ("persistent-session", "session")
                       else nullcontext())
            with context as session:
                for key in schedule:
                    row = probe(root, key, policy, 12, learn=policy == "hybrid" and key not in seen,
                                session=session)
                    rows.append(row)
                    seen.add(key)
                # Optional CLI diagnostics never enter a benchmark trial.
                if diagnostics:
                    counts = {"episodes": 0, "active_strategies": 0}
                    if any(r["stored"] for r in rows):
                        with (session.access() if session else connect(root)) as db:
                            counts["episodes"] = db.execute("SELECT count(*) FROM episodes").fetchone()[0]
                            counts["active_strategies"] = db.execute(
                                "SELECT count(*) FROM strategies WHERE state='ACTIVE'").fetchone()[0]
        elapsed = prof.report()
        require(not any(r["invalid_uses"] or r["false_completion"] or r["model_loaded"] for r in rows),
                "storage_verdict_failed")
        require(elapsed["connection_opens"] == elapsed["connection_closes"] and
                (session is None or session.cleanup_verified), "session_cleanup")
        if storage in ("session", "off", "stateless"):
            require(not (root/"local").exists(), "unexpected_disk_write")
        size = session.bytes if session else (database(root).stat().st_size
                                              if storage == "persistent" and database(root).exists() else 0)
    return {**elapsed, **counts, "storage": storage, "tasks": len(rows), "database_bytes": size,
            "read_ms": round(fsum(r["read_ms"] for r in rows), 4),
            "write_ms": round(fsum(r["write_ms"] for r in rows), 4),
            **{k: sum(r[k] for r in rows) for k in FIELDS},
            "signature": tuple(tuple(r[k] for k in FIELDS) + (r["status"], r["size_applied"]) for r in rows),
            "cleanup_verified": True}


def session_demo(storage):
    require(storage in MODES, "invalid_storage")
    r = trial(_schedule(DEV, 50), storage, diagnostics=True)
    del r["signature"]
    return {"mode": "storage-session", "split": "dev", "verified": True, "safe": True,
            "model_loaded": False, "model_score": None, "temporary": True, **r}


def _savings(samples, baseline, key):
    base = median(r[key] for r in baseline)
    return 1-median(r[key] for r in samples)/base if base else None


def _paired(samples, baseline):
    delta = [s["total_ms"]-b["total_ms"] for s, b in zip(samples, baseline, strict=True)]
    saved_calls = baseline[0]["calls"]-samples[0]["calls"]
    return {**distribution(delta), "wins": sum(d < 0 for d in delta),
            "calls": -saved_calls, "extra_ms_per_avoided_call_to_tie":
                round(max(0, median(delta))/saved_calls, 4) if saved_calls > 0 else None}


def _summarize(samples, baseline, stateless):
    first = samples[0]
    stable = (*FIELDS, "signature", "connection_opens", "connection_closes", "commits", "rollbacks")
    require(all(all(r[k] == first[k] for k in stable) for r in samples), "unstable_storage_result")
    result = {k: first[k] for k in (*FIELDS, "connection_opens", "connection_closes",
                                   "commits", "rollbacks", "tasks")}
    result["max_database_bytes"] = max(r["database_bytes"] for r in samples)
    result["timings"] = {k: distribution([r[k] for r in samples]) for k in COSTS}
    result["vs_stateless"] = _paired(samples, stateless)
    result["vs_persistent"] = _paired(samples, baseline)
    if first["storage"] in ("session", "persistent-session"):
        require(first["signature"] == baseline[0]["signature"], "storage_parity")
        saved = {k: _savings(samples, baseline, k) for k in ("connection_opens", "memory_ms", "total_ms")}
        result["savings"] = {k: round(v, 6) if v is not None else None for k, v in saved.items()}
        result["meets_targets"] = all(saved[k] is not None and saved[k] >= goal for k, goal in
                                      (("connection_opens", .70), ("memory_ms", .30), ("total_ms", .15)))
    return result


def storage_workload(split="check"):
    require(split in ("dev", "check"), "unknown_split")
    keys, repeats = (CHECK, TRIALS) if split == "check" else (DEV, len(ARMS))
    reports = {}
    first_win = {arm: {"calls_pct": None, "time_pct": None} for arm in ARMS[1:]}
    for rate in RATES:
        schedule = _schedule(keys, rate)
        trials = {arm: [] for arm in ARMS}
        for i in range(repeats):
            shift = i % len(ARMS)
            for arm in ARMS[shift:] + ARMS[:shift]:
                result = trial(schedule, arm)
                require(result["correct"] == len(schedule), "storage_quality")
                trials[arm].append(result)
        group = {p: _summarize(rows, trials["persistent"], trials["stateless"])
                 for p, rows in trials.items()}
        for arm in ARMS[1:]:
            diffs = group[arm]["vs_stateless"]
            for metric, label in (("calls", "calls_pct"), ("p50_ms", "time_pct")):
                if first_win[arm][label] is None and diffs[metric] < 0:
                    first_win[arm][label] = rate
        reports[str(rate)] = {"schedule": schedule, "policies": group}
    passed = {arm: all(reports[r]["policies"][arm]["meets_targets"] for r in ("50", "75"))
              for arm in ("persistent-session", "session")}
    return {"mode": "storage-workload", "split": split, "verified": True, "safe": True,
            "model_loaded": False, "model_score": None, "trials": repeats,
            "comparisons": len(keys)*len(RATES)*len(ARMS)*repeats,
            "cleanup_verified": True, "parity_verified": True, "meets_targets": passed,
            "observed_rates": first_win, "reports": reports}
