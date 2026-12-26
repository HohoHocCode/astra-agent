"""Development-only admission ablation. No change to planner learning."""
from pathlib import Path
from tempfile import TemporaryDirectory

from .experience_extractor import extract
from .experience_fixture import sample
from .memory_planner import experience_run
from .memory_policy import integrity, record
from .memory_profiler import Profiler, distribution
from .memory_session import MemorySession
from .memory_store import connect
from .protocol import require
from .relevance import Search
from .repository_index import RepositoryIndex


def retain(episode):
    # Count all failures, all recovered origins and every applied strategy.
    return not (episode.outcome == "completed" and episode.revisions == 0
                and not episode.lessons and not episode.failures and not episode.usage)


def _observations():
    project, files, query = sample("E01")
    query = query.replace("count_units", "preview_count_units")
    engine = Search(RepositoryIndex(files))
    events = []
    with TemporaryDirectory(prefix="astra-observations-") as folder:
        root = Path(folder).resolve(strict=True)
        with MemorySession(root, "session") as s:
            def investigate(cap=12):
                return experience_run(engine, query, project, mode="read", policy="hybrid",
                                      root=root, session=s, cap=cap)
            for _ in range(4):
                report = investigate()
                require(report["verified"] and report["memory"]["memory_checked"], "control_error")
                events.append(extract(engine, query, project, report))
            project, files, query = sample("E02")
            engine = Search(RepositoryIndex(files))
            for _ in range(2):
                report = investigate()
                events.append(extract(engine, query, project, report))
            require(events[-1].origin == events[-2].origin and len(events[-1].lessons) == 1,
                    "origin_mismatch")
            with s.access(write=True) as db:
                for event in events[-2:]:
                    require(record(db, event), "admission_setup")
            strategy = events[-1].lessons[0][0]
            for cap in (12, 4):
                report = investigate(cap)
                require(report["memory"]["applied"] == ["prefer_candidate"]
                        and report["verified"] == (cap == 12), "admission_usage")
                events.append(extract(engine, query, project, report, applied=(strategy,)))
    return tuple(events)


def _run(events, selective):
    with TemporaryDirectory(prefix="astra-admission-") as tmp:
        root = Path(tmp)
        with Profiler() as profiler, MemorySession(root, "persistent-session") as session:
            for event in events:
                if not selective or retain(event):
                    with session.access(write=True) as db:
                        require(record(db, event), "admission_failed")
        timing = profiler.report()
        require(session.cleanup_verified, "session_cleanup")
        with connect(root) as db:
            integrity(db)
            tables = ("strategies", "failures", "evidence_refs", "memory_usage")
            effects = {t: tuple(tuple(row) for row in db.execute(f"SELECT * FROM {t} ORDER BY rowid"))
                       for t in tables}
            require(db.execute("SELECT count(*) FROM strategies WHERE state='DISPUTED'").fetchone()[0] == 1
                    and len(effects["memory_usage"]) == 2 and len(effects["evidence_refs"]) == 1
                    and db.execute("SELECT sum(occurrences) FROM failures").fetchone()[0] == 3,
                    "admission_history_lost")
            require(db.execute("SELECT count(*) FROM episodes").fetchone()[0] == timing["records"],
                    "admission_count")
        return timing, effects


def selective():
    events = _observations()
    results = {False: [], True: []}
    for i in range(5):
        effects = {}
        for setting in ((True, False) if i % 2 else (False, True)):
            timed, effects[setting] = _run(events, setting)
            results[setting].append(timed)
        require(effects[False] == effects[True], "admission_effects_differ")
    return {"mode": "selective-admission", "split": "dev", "verified": True, "safe": True,
            "model_loaded": False, "temporary": True, "history_effects_equal": True,
            "trials": 5, "events": len(events), "disputed": 1, "usage": 2, "evidence_origins": 1,
            "failure_occurrences": 3, "arms": {
                ("selective" if flag else "all"): {"writes": rows[0]["records"],
                    **distribution([r["total_ms"] for r in rows])} for flag, rows in results.items()}}
