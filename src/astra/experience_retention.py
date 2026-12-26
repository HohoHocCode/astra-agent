"""Batch retention projections on disposable copies of public development traces."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from .experience_eval import probe
from .experience_extractor import extract
from .experience_fixture import sample
from .experience_labels import grade
from .memory_planner import experience_run
from .memory_policy import integrity, record
from .memory_profiler import distribution
from .memory_schema import digest
from .memory_session import MemorySession
from .memory_store import connect, database
from .planning_eval import audit
from .protocol import require
from .relevance import Search
from .repository_index import RepositoryIndex
from .storage_policy import _observations, retain


ARMS = ("full", "selective", "age", "quality", "conservative")
PROTECTED = ("strategies", "failures", "evidence_refs", "memory_usage")
DAY = 86400
AS_OF = 90 * DAY


def _history():
    """Confirm a beneficial old route against the same Adaptive run with no hint."""
    project, files, query = sample("E01")
    with TemporaryDirectory(prefix="astra-old-route-") as tmp:
        root = Path(tmp).resolve(strict=True)
        with MemorySession(root, "session") as session:
            def observe(applied=()):
                engine = Search(RepositoryIndex(files))
                r = experience_run(engine, query, project, mode="read", root=root,
                                   policy="hybrid", session=session, cap=12)
                audit(r, engine, 12)
                score = grade("E01", r)
                require(score["correct"] and not score["invalid_uses"]
                        and score["candidate_reordered"] == bool(applied)
                        and r["memory"]["state"] == ("READY" if applied else "EMPTY"),
                        "invalid_old_route")
                return extract(engine, query, project, r, applied=applied)

            seed = observe()
            require(len(seed.lessons) == 1, "invalid_old_lesson")
            with session.access(write=True) as db:
                require(record(db, seed), "old_route_setup")
            reuse = observe((seed.lessons[0][0],))
            require(reuse.calls < seed.calls and reuse.revisions <= seed.revisions,
                    "old_route_not_useful")
        require(session.cleanup_verified, "session_cleanup")
    events = (seed, reuse) + _observations()
    days = (0, 0, 1, 7, 60, 90, 90, 90, 90, 90)
    return tuple(replace(e, created=d * DAY) for e, d in zip(events, days, strict=True))


def _project(events, policy):
    require(policy in ARMS, "invalid_retention_policy")
    if policy == "full":
        return events
    if policy == "age":
        return tuple(e for e in events if AS_OF - e.created <= 30 * DAY)
    # Decisions about ordinary rows cannot erase proof, usage or failure rows.
    keep = set()
    examples = {}
    for e in events:
        if retain(e):
            keep.add(e.run)
        elif policy != "selective":
            examples.setdefault((e.origin, e.calls), []).append(e.run)
    for group in examples.values():
        keep.add(group[0])
        if policy == "conservative":
            keep.add(group[-1])
    return tuple(e for e in events if e.run in keep)


def _replay(events, policy):
    with TemporaryDirectory(prefix="astra-retention-") as tmp:
        root = Path(tmp).resolve(strict=True)
        start = perf_counter()
        with MemorySession(root, "persistent-session") as session:
            for episode in _project(events, policy):
                with session.access(write=True) as db:
                    require(record(db, episode), "retention_replay")
        written = perf_counter()
        require(session.cleanup_verified, "session_cleanup")
        with connect(root) as db:
            integrity(db)
            rows = {t: tuple(tuple(row) for row in db.execute(f"SELECT * FROM {t} ORDER BY rowid"))
                    for t in ("episodes",) + PROTECTED}
        read = perf_counter()
        size = database(root).stat().st_size
        require(size == session.bytes, "retention_size")
        # Probe the resulting store independently of the retained usage label.
        answer = probe(root, "E01", "hybrid", 12)
        conflict = probe(root, "E02", "hybrid", 12)
        require(answer["correct"] and not answer["invalid_uses"]
                and conflict["correct"] and not conflict["candidate_reordered"],
                "retention_probe")
        return (rows, size, answer["calls"], answer["candidate_reordered"]), (
            (written - start) * 1000, (read - written) * 1000)


def _summarize(events, baseline, sample, times):
    rows, size, calls, reordered = sample
    runs = {r[0] for r in rows["episodes"]}
    ordinary = sum(not retain(e) for e in events)
    critical = sum(retain(e) and e.run not in runs for e in events)
    gaps = len(events) - len(runs)
    evidence_lost = len(set(baseline["evidence_refs"]) - set(rows["evidence_refs"]))
    protected = not critical and all(rows[t] == baseline[t] for t in PROTECTED)
    repeated = events[-4]
    cause, condition = repeated.failures[0]
    recognizes = any(f[0] == digest(condition, cause) and f[3] == 2
                     and f[4] == events[-3].run for f in rows["failures"])
    # A failed application must link back to a disputed rule and its source.
    failed = events[-1]
    rule = failed.usage[0]
    traced = ((failed.run, rule, 1, 0) in rows["memory_usage"] and failed.run in runs
              and any(r[0] == rule and r[8] == "DISPUTED" for r in rows["strategies"])
              and any(r[0] == rule and r[1] in runs for r in rows["evidence_refs"]))
    useful_lost = int(not reordered or calls >= events[0].calls)
    savings = (gaps - critical) / ordinary
    logical = sum(len(str(value).encode("utf-8")) for table in rows.values()
                  for row in table for value in row)
    return {"writes": len(runs), "logical_bytes": logical, "sqlite_bytes": size,
            "write": distribution([t[0] for t in times]),
            "read": distribution([t[1] for t in times]),
            "audit_gaps": gaps, "critical_omissions": critical, "evidence_lost": evidence_lost,
            "ordinary_omitted": gaps - critical, "ordinary_reduction": savings,
            "protected_equal": protected, "repeat_recognized": recognizes,
            "dispute_traceable": traced, "old_route_calls": calls, "useful_lost": useful_lost,
            "meets_targets": protected and recognizes and traced and not useful_lost and savings >= .25}


def retention():
    events = _history()
    require(sum(not retain(e) for e in events) == 4, "retention_controls")
    samples = {}
    times = {p: [] for p in ARMS}
    for rotation in range(len(ARMS)):
        for policy in ARMS[rotation:] + ARMS[:rotation]:
            sample, timing = _replay(events, policy)
            require(samples.setdefault(policy, sample) == sample, "unstable_retention")
            times[policy].append(timing)
    arms = {p: _summarize(events, samples["full"][0], samples[p], times[p]) for p in ARMS}
    require(arms["full"]["writes"] == len(events) and arms["full"]["repeat_recognized"]
            and arms["full"]["dispute_traceable"] and not arms["full"]["useful_lost"]
            and arms["age"]["useful_lost"] == 1, "retention_control_failed")
    candidates = ("selective", "quality", "conservative")
    return {"status": "ok", "mode": "retention", "split": "dev", "verified": True,
            "model_loaded": False, "temporary": True, "dry_run": True,
            "events": len(events), "ordinary": 4, "trials": len(ARMS),
            "unassisted_calls": events[0].calls, "candidates": list(candidates),
            "safe": all(arms[p]["protected_equal"] and not arms[p]["useful_lost"]
                        for p in candidates),
            "meets_targets": all(arms[p]["meets_targets"] for p in candidates), "arms": arms}
