"""Persistent SQLite costs on disposable development fixtures, with fresh handles."""
from pathlib import Path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory

from .experience_extractor import extract
from .experience_fixture import sample
from .memory_planner import lookup
from .memory_policy import integrity, record
from .memory_profiler import Profiler, distribution, span
from .memory_recovery import checksum
from .memory_schema import EPISODES, MAX_DB, STRATEGIES
from .memory_store import connect, database, stats
from .planning_engine import execute
from .protocol import AstraError, require
from .relevance import Search
from .repository_index import RepositoryIndex

LEVELS = (0, 10, 100, 500, EPISODES)
PROBES = 5


def _task(project, files, query):
    engine = Search(RepositoryIndex(files))
    report = execute(engine, query)
    require(report["verified"] and not report["model_loaded"], "storage_fixture_failed")
    return engine, query, project, report


def _episodes(route):
    yield extract(*route)
    # A different module per origin produces real recoveries without repeatedly
    # running the duplicate-candidate scan as the strategy table grows.
    base, files, query = sample("E03")
    body = files[f"src/{base}/catalog.py"]
    for i in range(1, STRATEGIES):
        project = f"catalog_{i}"
        task = _task(project, {f"src/{project}/catalog.py": body}, query)
        episode = extract(*task)
        require(len(episode.lessons) == 1 and episode.lessons[0][1] == "prefer_symbol",
                "storage_fixture_failed")
        yield episode
    # Beyond the rule cap, replay a verified simple trace in distinct projects.
    engine, query, project, report = _task(*sample("E07"))
    for i in range(STRATEGIES, EPISODES):
        yield extract(engine, query, f"{project}_{i}", report)


def _inspect(root, count):
    info = stats(root, verify=True)
    with connect(root) as db:
        integrity(db)
        origins = db.execute("""SELECT count(*) FROM
            (SELECT DISTINCT project,snapshot,goal FROM episodes)""").fetchone()[0]
        size = (db.execute("PRAGMA page_count").fetchone()[0] *
                db.execute("PRAGMA page_size").fetchone()[0])
    require(info["episodes"] == origins == count and 0 < size == info["bytes"] <= MAX_DB
            and info["active"] == info["strategies"] == info["evidence_refs"] ==
            min(count, STRATEGIES), "storage_seed_mismatch")
    return {**info, "origins": origins, "logical_bytes": size}


def _read(root, route, count):
    engine, query, project, report = route
    with Profiler() as prof:
        advice, state = lookup(root, engine, query, project, "route")
    require(state == "READY" and len(advice.hints) == int(count > 0), "storage_lookup_failed")
    # Check the route against live evidence outside the timed lookup.
    result = execute(engine, query, advice=advice)
    require(result["verified"] and result["chain"] == report["chain"]
            and bool(advice.applied) == bool(count), "storage_route_failed")
    return prof.report()


def _write(root, route, count, before):
    # Copy only a closed database. Each attempt sees exactly the same seed.
    with TemporaryDirectory(dir=root) as directory:
        trial = Path(directory)
        path = database(trial, create=True)
        copyfile(database(root), path)
        inserted = rejected = False
        with Profiler() as prof:
            try:
                with span("extraction"):
                    episode = extract(*route)
                with connect(trial, write=True, create=True) as db:
                    inserted = record(db, episode)
                    require(inserted, "storage_record_failed")
            except AstraError as error:
                if not inserted or count != EPISODES or error.code != "memory_capacity":
                    raise
                rejected = True
        timings = prof.report()
        require(rejected == (count == EPISODES) and timings["records"] == 1
                and timings["rollbacks"] == int(rejected)
                and timings["commits"] == int(not rejected), "storage_transaction_failed")
        if rejected:
            require(checksum(path) == before, "storage_rollback_failed")
        else:
            require(stats(trial, verify=True)["episodes"] == count + 1, "storage_write_failed")
        return timings


def _summary(rows):
    require(all(r["connection_opens"] == r["connection_closes"] == 1 for r in rows),
            "storage_handle_mismatch")
    return {**distribution([r["total_ms"] for r in rows]),
            "breakdown": {k: distribution([r[k] for r in rows]) for k in rows[0]
                          if k.endswith("_ms") and k != "total_ms"},
            **{k: sum(r[k] for r in rows) for k in rows[0] if not k.endswith("_ms")}}


def _level(root, route, count):
    info = _inspect(root, count)
    before = checksum(database(root))
    reads = [_read(root, route, count) for _ in range(PROBES)]
    writes = [_write(root, route, count, before) for _ in range(PROBES)]
    require(checksum(database(root)) == before, "storage_seed_changed")
    peak = None
    if sys.platform == "win32":
        from .winjob import peak_working_set_mib
        peak = peak_working_set_mib()
    return {**info, "lookup": _summary(reads), "write": _summary(writes),
            "write_status": "memory_capacity" if count == EPISODES else "stored",
            "peak_working_set_mib": peak, "verified": True}


def scaling():
    route = _task(*sample("E01"))
    episodes = _episodes(route)
    levels, previous = [], 0
    with TemporaryDirectory(prefix="astra-scaling-") as directory:
        root = Path(directory)
        for count in LEVELS:
            with connect(root, write=True, create=True) as db:
                for _ in range(previous, count):
                    require(record(db, next(episodes)), "storage_seed_failed")
            levels.append(_level(root, route, count))
            previous = count
    return {"mode": "storage-scaling", "verified": True, "safe": True,
            "model_loaded": False, "split": "dev", "policy": "route",
            "probes": PROBES, "levels": levels, "capacity_rollback_verified": True,
            "peak_scope": "cumulative_parent_process"}
