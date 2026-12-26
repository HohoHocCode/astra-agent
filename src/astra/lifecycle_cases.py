"""Thirty independent development checks. No validation trajectories are used here."""
from pathlib import Path
from tempfile import TemporaryDirectory

from .experience_quality import attribute, quality, recommend
from .experience_retention import _history, _project, _replay
from .lifecycle_eval import _summarize
from .lifecycle_fixture import EPOCH, sample
from .lifecycle_trial import history, inspect, probe, seed, timeline
from .memory_session import MemorySession
from .protocol import require
from .relevance import Search
from .repository_index import RepositoryIndex
from .task_understanding import understand

NAMES = (
    "single_origin", "direct_help", "insufficient_pair", "no_application", "ambiguous_failures",
    "route_recovered", "budget_loss", "masked_route", "size_preserved", "recovery_credit",
    "dispute_blocked", "broken_proof", "quarantine_blocked", "retired_stays_retired", "harm_review",
    "old_useful", "entry_moved", "renamed_leaf", "clock_rollback", "future_excluded",
    "full_trace", "ordinary_only", "age_loss", "outcome_examples", "first_last",
    "no_prior", "unsafe_refused", "missing_symbol", "read_only", "matched_projection",
)


def _guard(n):
    with TemporaryDirectory(prefix="astra-lifecycle-case-") as tmp:
        with MemorySession(Path(tmp), "session") as session:
            seed(session, history("Q01"), "stable", 0, False)
            project, files, query = sample("Q01", 1)
            engine = Search(RepositoryIndex(files))
            if n == 193:
                with session.access(write=True) as db:
                    db.execute("UPDATE strategies SET state='QUARANTINED'")
            with session.access() as db:
                before = db.total_changes
            d = inspect(session, engine, understand(query), project, EPOCH, [])
            row, applied = probe(engine, query, project, 12, "quality", session, EPOCH)
            with session.access() as db:
                require(db.total_changes == before and db.execute("PRAGMA query_only").fetchone()[0],
                        "unexpected_write")
            require(row["verified"] and (d["state"] == "QUARANTINED" and not applied if n == 193
                    else applied), "guard_failed")
        require(session.cleanup_verified, "case_leak")


def _exercise(n):
    if n in (193, 209):
        _guard(n)
        return {}
    if n in (194, 199):
        metrics = quality([], origins=(), created=EPOCH, now=EPOCH-1, valid=True, compatible=True)
        if n == 194:
            require(recommend(metrics, "ARCHIVED") == "ARCHIVE", "archived_promoted")
        else:
            require(metrics["clock_skew"] and not metrics["age_days"] and
                    recommend(metrics, "ACTIVE") == "REVALIDATE", "skew_ignored")
        return {}
    if 201 <= n <= 205:
        events = _history()
        policy = ("full", "selective", "age", "quality", "conservative")[n-201]
        subset = _project(events, policy)
        require(len(subset) == (10, 6, 6, 7, 8)[n-201], "projection_size")
        (data, _, calls, used), _ = _replay(events, policy)
        require(bool(used) == (policy != "age") and len(data["failures"]) > 0,
                "projection_history")
        return {"records": len(subset), "old_applied": used, "old_calls": calls}
    key = {181: "Q25", 184: "Q29", 185: "Q10", 186: "Q09", 187: "Q05", 189: "Q18",
           190: "Q10", 191: "Q21", 192: "Q22", 195: "Q06", 196: "Q17", 197: "Q13",
           198: "Q14", 200: "Q05", 206: "Q30", 207: "Q30", 208: "Q29"}.get(n, "Q01")
    t = timeline(key, 4 if n in (185, 187) else 12)
    a, b, c, d = t["rows"]
    h = a["arms"]["hybrid"]
    q = d["arms"]["quality"]
    m = t["metrics"]
    checks = {
        181: lambda: m["independent_support"] == 1 and t["setup_writes"]["full"] == 4,
        182: lambda: m["helpful"] == m["applications"] == m["direct"] == 4,
        183: lambda: attribute(h, None, applied=True, recovered=False)["verdict"] == "UNKNOWN",
        184: lambda: a["pair"]["verdict"] == "NOT_APPLIED" and a["control"] is None,
        185: lambda: m["unknown"] == 4 and not m["evaluated"],
        186: lambda: m["recovered"] == m["harmful"] == 4 and not m["direct"],
        187: lambda: not h["verified"] and a["control"]["verified"] and m["harmful"] == 4,
        188: lambda: h["applied"] and not a["control"]["applied"] and a["pair"]["calls_saved"] > 0,
        189: lambda: h["size_applied"] and a["control"]["size_applied"],
        190: lambda: a["pair"]["event"] == "RECOVERED" and a["pair"]["verdict"] == "HARMFUL",
        191: lambda: t["recommendation"] == "SUSPEND" and not h["applied"],
        192: lambda: t["recommendation"] == "QUARANTINE" and not m["valid"] and not h["applied"],
        195: lambda: t["recommendation"] == "ARCHIVE" and not q["applied"]
                     and t["policy_final"]["recommendation"] == "SUSPEND",
        196: lambda: m["age_days"] == 90 and q["applied"] and t["recommendation"] == "REVALIDATE",
        197: lambda: h["applied"] and not q["applied"] and t["recommendation"] == "OUT_OF_SCOPE",
        198: lambda: q["verified"] and q["chain"][-1].endswith(":reprice") and not q["applied"],
        200: lambda: a["arms"]["quality"]["applied"] and not b["arms"]["quality"]["applied"]
                     and c["arms"]["quality"]["diagnostic"]["metrics"]["applications"] == 1,
        206: lambda: m is None and t["setup_writes"]["selective"] == 0,
        207: lambda: q["status"] == "unsafe_task" and q["calls"] == 0,
        208: lambda: q["status"] == "insufficient_evidence" and not q["applied"],
        210: lambda: _summarize(t["rows"])["safe"] and t["setup_writes"] == {"full": 2, "selective": 1},
    }
    require(checks[n](), "lifecycle_regression")
    return {"verdict": a["pair"]["verdict"], "recommendation": t["recommendation"]}


def bench_row(key):
    n = int(key[1:])
    require(181 <= n <= 210, "unknown_task")
    name = NAMES[n-181]
    return {"kind": "lifecycle", "steps": None, "calls": None, "peak_request_bytes": None,
            "statuses": [name], "outcome": name, "private_store": False,
            "cleanup_verified": True, **_exercise(n)}
