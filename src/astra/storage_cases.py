"""S151–S180 run only on disposable storage and development fixtures."""
from pathlib import Path
from tempfile import TemporaryDirectory

from .experience_eval import probe
from .experience_fixture import DEV
from .experience_workload import _schedule
from .memory_profiler import Profiler, distribution, span
from .memory_session import MemorySession
from .memory_store import database
from .protocol import AstraError, require
from .storage_policy import _observations, _run, retain
from .storage_reliability import _exercise
from .storage_workload import trial


NAMES = ("exclusive", "opening", "schema", "clock", "quantile",
         "empty", "ram_isolation", "lazy_control", "ram_reuse", "bounded_pages",
         "disk_reuse", "committed_visible", "external_dispute", "schema_change", "restart",
         "admit", "repeat_origin", "preserve_usage", "preserve_failure", "dispute_retained",
         "locked_timeout", "broken_database", "rollback", "interrupted", "capacity",
         "same_calls", "repeat_mix", "read_only", "remaining_handles", "matched_session")
DRILLS = ("empty", "ram_isolation", "committed_visible", "external_dispute", "schema_change",
          "restart", "locked_timeout", "broken_database", "rollback", "interrupted", "remaining_handles")


def exercise(n, root):
    if n <= 155:
        if n == 151:
            with Profiler(clock=iter((0, 10, 20, 50, 70, 80)).__next__) as p:
                with span("lookup"):
                    with span("validation"):
                        pass
            r = p.report()
            require(r["lookup_ms"] == r["validation_ms"] == .00003 and
                    r["other_ms"] == .00002, "timer_overlap")
        elif n in (152, 153):
            with Profiler() as p, MemorySession(root, "persistent-session") as s:
                with s.access(write=True):
                    pass
            r = p.report()
            require(r["connection_opens"] == r["connection_closes"] == 1 and
                    r["commits"] == 2 and r["schema_check_ms"] >= 0, "schema_count")
            if n == 153:
                with Profiler() as second, MemorySession(root, "persistent-session") as s:
                    with s.access() as db:
                        require(db.execute("PRAGMA query_only").fetchone()[0], "query_only")
                require(second.report()["commits"] == 1, "unexpected_initialization")
        elif n == 154:
            with Profiler() as p:
                probe(root, "E01", "stateless", 12)
            r = p.report()
            require(r["memory_ms"] == 0 and r["total_ms"] == r["other_ms"], "stateless_charge")
        else:
            require(distribution(list(range(1, 21))) == {"p50_ms": 10.5, "p95_ms": 19}, "bad_p95")
        return {}
    name = NAMES[n-151]
    if name in DRILLS:
        _exercise(name, root)
    elif n == 175:
        for kind in ("page_limit", "row_limit"):
            with TemporaryDirectory(dir=root) as tmp:
                _exercise(kind, Path(tmp))
    elif n in (158, 159, 160, 161, 178):
        disk = n in (161, 178)
        with MemorySession(root, "persistent-session" if disk else "session") as s:
            key = "E03" if n == 158 else "E01"
            a = probe(root, key, "hybrid", 12, learn=True, session=s)
            if disk:
                before = database(root).read_bytes()
            b = probe(root, key, "hybrid", 12, session=s)
            require(a["correct"] and b["correct"] and s.opens == int(n != 158), "reuse_failure")
            if n == 158:
                require(not a["stored"] and not a["lookups"], "control_storage")
            elif n == 160:
                with s.access() as db:
                    require(db.execute("PRAGMA page_count").fetchone()[0] *
                            db.execute("PRAGMA page_size").fetchone()[0] == s.bytes, "size_error")
            elif n == 178:
                require(database(root).read_bytes() == before and not b["stored"], "read_mutation")
            else:
                require(a["calls"] == 6 and b["calls"] == 4, "missing_reuse")
        require(s.cleanup_verified and (disk or not (root/"local").exists()), "storage_leak")
        return {"connection_opens": s.opens, "database_bytes": s.bytes, "calls": b["calls"]}
    elif 166 <= n <= 170:
        events = _observations()
        require([retain(e) for e in events] == [False]*4 + [True]*4, "incorrect_admission")
        if n == 167:
            require(events[4].origin == events[5].origin and events[4].run != events[5].run,
                    "origin_lost")
        elif n == 168:
            require(events[6].usage == events[7].usage and events[6].usage, "lost_usage")
        elif n == 169:
            require(events[7].failures and events[7].outcome == "budget_exhausted", "lost_failure")
        elif n == 170:
            full, left = _run(events, False)
            selected, right = _run(events, True)
            require(left == right and selected["records"] == 4 and full["records"] == 8,
                    "admission_mismatch")
            return {"all_writes": 8, "selective_writes": 4}
    elif n == 177:
        require([len(set(_schedule(DEV, r))) for r in (0, 25, 50, 75)] == [16, 12, 8, 4],
                "invalid_mix")
    elif n in (176, 180):
        schedule = _schedule(DEV, 75)
        a = trial(schedule, "persistent")
        b = trial(schedule, "session" if n == 176 else "persistent-session")
        require(a["signature"] == b["signature"] and a["correct"] == 16 and
                a["connection_opens"] == 14 and b["connection_opens"] == 1, "session_mismatch")
        return {"before": a["connection_opens"], "connection_opens": b["connection_opens"],
                "calls": b["calls"], "correct": b["correct"]}
    else:
        raise AstraError("unknown_task")
    return {}


def bench_row(key):
    n = int(key[1:])
    require(151 <= n <= 180, "unknown_task")
    with TemporaryDirectory(prefix="astra-storage-case-") as tmp:
        extra = exercise(n, Path(tmp).resolve(strict=True))
    name = NAMES[n-151]
    return {"kind": "storage", "steps": None, "calls": None, "peak_request_bytes": None,
            "statuses": [name], "outcome": name, "private_store": False,
            "cleanup_verified": True, **extra}
