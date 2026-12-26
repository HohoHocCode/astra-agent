"""Bounded Y worker. No project IDs, expected paths, answers or arbitrary entry points."""
import json
from pathlib import Path
import sys
from time import perf_counter

if __name__ == "__main__":
    packet = sys.stdin.buffer.read(1024 * 1024 + 1)
    if not packet or len(packet) > 1024 * 1024:
        sys.exit(2)
    sys.path.insert(0, str(Path.cwd() / "src"))

from astra.experience_extractor import Experience, goal_id
from astra.experience_selector import Selector
from astra.memory_policy import record
from astra.memory_retrieval import Advice, preflight, retrieve
from astra.memory_schema import digest
from astra.memory_session import MemorySession
from astra.planning_engine import execute
from astra.protocol import require
from astra.relevance import Search
from astra.repository_index import RepositoryIndex
from astra.sandbox_worker import EPOCH, Signal, _seed, _stamp
from astra.task_understanding import understand


def validate(data, arm):
    shared = {"project", "query", "files", "order", "history", "source"}
    require(data.get("history") in ("controlled", "learned")
            and type(data.get("order")) is int and data["order"] in (0, 1),
            "invalid_history_request")
    source = "empty" if arm == "stateless" else data["history"]
    extra = {"controlled": {"route", "seed"}, "learned": {"episode"}, "empty": set()}
    require(data.get("source") == source and set(data) == shared | extra[source],
            "invalid_worker_fields")


def _restore(session, data, engine, goal):
    if data["source"] == "controlled" and data["route"]:
        _seed(session, data["project"], RepositoryIndex(data["seed"] or data["files"]),
              goal, data["route"])
    if data["source"] == "learned":
        if data["episode"] is None:
            require(goal.intent in ("unsafe", "unknown"), "missing_learning_episode")
            return EPOCH
        episode = Experience(**data["episode"])
        require(episode.project == digest(data["project"]) and episode.goal == goal_id(goal)
                and episode.snapshot == engine.index.digest and episode.intent == goal.intent
                and not episode.usage, "learning_origin_mismatch")
        with session.access(write=True) as db:
            require(record(db, episode), "learning_record_failed")
        return episode.created
    return EPOCH


def _trial(data, cap, arm, mask=None):
    validate(data, arm)
    project, files, query = (data[k] for k in ("project", "files", "query"))
    engine = Search(RepositoryIndex(files))
    with MemorySession(Path.cwd().parent / "state", "session") as session:
        setup = perf_counter()
        created = _restore(session, data, engine, understand(query))
        restore_ms = (perf_counter()-setup)*1000
        before = _stamp(session)
        start = perf_counter()
        goal = understand(query)
        matched = []

        def recall():
            with session.access() as db:
                if db is None:
                    return Advice(), "EMPTY"
                advice = retrieve(db, engine, goal, project, "route", now=created+86400)
            require(len(advice.hints) <= 1, "ambiguous_intervention")
            if mask is not None:
                require([h["id"] for h in advice.hints] == [mask], "unmatched_control")
                matched.append(mask)
                advice = Advice()
            return advice, "READY"

        selector = None
        if goal.intent in ("unsafe", "unknown"):
            advice = None
        elif arm == "stateless":
            advice = preflight()
        elif arm == "hybrid":
            selector = advice = Selector(goal, cap, "hybrid", recall)
        elif arm in ("index", "candidate"):
            policy = "NO_OP" if arm == "index" else "ROUTE_CONSISTENCY_V1"
            selector = advice = Signal(goal, cap, recall, policy)
        else:
            from astra.generalization_arms import SingleEdge
            selector = advice = SingleEdge(goal, cap, recall, arm)
        report = execute(engine, query, "adaptive", cap, advice=advice)
        elapsed = (perf_counter()-start)*1000
        require(before == _stamp(session), "history_changed")
        engine.index.assert_same(files)
        applied = selector.applied if selector else []
        if applied:
            first = next(r for r in report["observations"]
                         if r["action"] in ("read_scope", "read_symbol"))
            require(len(applied) == 1 and mask is None and
                    digest(first["arguments"]["ref"]) == selector.route.hints[0]["target"],
                    "unlinked_application")
        require(mask is None or matched == [mask], "unmatched_control")
        if getattr(selector, "lookups", 0):
            require([r["action"] for r in report["observations"][:2]] ==
                    ["rank_files", "search_symbols"], "unexpected_signal_stage")
    require(session.cleanup_verified, "learning_session_leak")
    raw = dict(report=report, ms=elapsed, restore_ms=restore_ms, applied=bool(applied),
               retrieved=bool(selector and selector.route.hints),
               hint_target=(selector.route.hints[0]["target"]
                            if selector and selector.route.hints else None),
               index_checks=getattr(selector, "lookups", 0), scanned=getattr(selector, "scan", 0),
               signal_ms=getattr(selector, "signal_ms", 0.0))
    return raw, applied[0] if applied else None


def _batch(data):
    policy, jobs = data["policy"], data["jobs"]
    require(policy in (None, "ROUTE_CONSISTENCY_V1") and 0 < len(jobs) <= 128,
            "invalid_generalization_batch")
    arms = ("stateless", "hybrid")
    if policy is not None:
        import astra.candidate_strategy
        import astra.generalization_arms
        arms = ("index", "candidate", "original_only", "hint_only")
    rows = []
    for sample, cap, arm in jobs:
        require(arm in arms and type(cap) is int and cap in (4, 12), "invalid_generalization_arm")
        result, target = _trial(sample, cap, arm)
        shadow = None
        if target and arm == "hybrid":
            shadow, _ = _trial(sample, cap, arm, target)
        rows.append([digest(sample, cap, arm), result, shadow])
    return rows


if __name__ == "__main__":
    def refuse(event, args):
        if event in ("socket.connect", "socket.bind", "os.system", "subprocess.Popen"):
            raise PermissionError()

    sys.addaudithook(refuse)
    print(json.dumps(_batch(json.loads(packet)), separators=(",", ":")))
