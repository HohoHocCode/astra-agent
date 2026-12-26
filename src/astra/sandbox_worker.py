"""Bundled child entry point. Read a single bounded batch after job assignment."""
import json
from pathlib import Path
import sys
from time import perf_counter

if __name__ == "__main__":
    packet = sys.stdin.buffer.read(1024 * 1024 + 1)
    if len(packet) > 1024 * 1024 or not packet:
        sys.exit(2)
    sys.path.insert(0, str(Path.cwd() / "src"))

from astra.experience_extractor import Experience, goal_id
from astra.experience_selector import Selector
from astra.memory_policy import record
from astra.memory_retrieval import Advice, preflight, retrieve
from astra.memory_schema import digest, rule_id
from astra.memory_session import MemorySession
from astra.planning_engine import execute
from astra.protocol import require
from astra.relevance import Search
from astra.repository_index import RepositoryIndex
from astra.task_understanding import matches, understand

EPOCH = 1700000000


def _seed(session, project, index, goal, ref):
    # Same synthetic record as A09, without the analysis or grader imports.
    target = digest(ref)
    identity = rule_id(index.digest, goal_id(goal), "prefer_candidate", target)
    lesson = Experience(
        run=digest("synthetic-run", project, identity)[:32], project=digest(project),
        snapshot=index.digest, goal=goal_id(goal), intent=goal.intent, outcome="completed",
        calls=6, revisions=1, created=EPOCH, usage=(),
        lessons=((identity, "prefer_candidate", target, digest("synthetic-proof", identity)),),
        failures=(("insufficient_evidence", digest(target)),))
    with session.access(write=True) as db:
        require(record(db, lesson), "seed_rejected")


def _stamp(session):
    with session.access() as db:
        if db is None:
            return None
        return db.total_changes, digest(*db.iterdump())


class Signal(Selector):
    """All new catalog access lives here, outside the decision function."""

    def __init__(self, goal, cap, recall, policy):
        super().__init__(goal, cap, "hybrid", recall)
        self.goal, self.cap, self.policy = goal, cap, policy
        self.lookups = self.scan = 0
        self.signal_ms = 0.0

    def reorder(self, catalog, choices):
        from astra.candidate_strategy import keep_original

        proposed = super().reorder(catalog, choices)
        if (not self.applied or self.cap != 4 or len(choices) != 2
                or self.goal.intent != "trace_execution" or len(self.goal.anchors) != 2):
            return proposed
        start = perf_counter()
        self.scan = len(catalog.rows)
        targets = [r for r in catalog.rows if matches(r, self.goal.anchors[1])]
        if len(targets) == 1:
            self.lookups = 2
            original, hinted = ((r, targets[0]) in catalog.edges for r in choices)
            if keep_original(self.policy, original, hinted):
                self.route.applied.clear()
                proposed = choices
        self.signal_ms = (perf_counter() - start) * 1000
        return proposed


def _trial(data, cap, arm, policy, mask=None):
    project, files, query = (data[k] for k in ("project", "files", "query"))
    engine = Search(RepositoryIndex(files))
    with MemorySession(Path.cwd().parent / "state", "session") as session:
        if data["route"] and arm != "stateless":
            _seed(session, project, RepositoryIndex(data["seed"] or files),
                  understand(query), data["route"])
        stamp = _stamp(session)
        start = perf_counter()
        goal = understand(query)

        def recall():
            with session.access() as db:
                if db is None:
                    return Advice(), "EMPTY"
                route = retrieve(db, engine, goal, project, "route", now=EPOCH+86400)
            require(len(route.hints) <= 1, "ambiguous_intervention")
            if mask is not None:
                require([h["id"] for h in route.hints] == [mask], "unmatched_control")
                route = Advice()
            return route, "READY"

        selector = None
        if goal.intent in ("unknown", "unsafe"):
            advice = None
        elif arm == "stateless":
            advice = preflight()
        elif arm == "hybrid":
            selector = advice = Selector(goal, cap, "hybrid", recall)
        else:
            selector = advice = Signal(goal, cap, recall, "NO_OP" if arm == "index" else policy)
        report = execute(engine, query, "adaptive", cap, advice=advice)
        ms = (perf_counter() - start) * 1000
        require(stamp == _stamp(session), "sandbox_history_changed")
        engine.index.assert_same(files)
        applied = selector.applied if selector else []
        if applied:
            first = next(r for r in report["observations"]
                         if r["action"] in ("read_scope", "read_symbol"))
            require(len(applied) == 1 and not mask and
                    digest(first["arguments"]["ref"]) == selector.route.hints[0]["target"],
                    "unlinked_application")
        if isinstance(selector, Signal) and selector.lookups:
            require([r["action"] for r in report["observations"][:2]] ==
                    ["rank_files", "search_symbols"], "unexpected_signal_stage")
    require(session.cleanup_verified, "sandbox_session_leak")
    return {"report": report, "ms": ms, "applied": bool(applied),
            "index_checks": getattr(selector, "lookups", 0),
            "scanned": getattr(selector, "scan", 0),
            "signal_ms": getattr(selector, "signal_ms", 0.0)}, applied[0] if applied else None


def _batch(data):
    policy, jobs = data["policy"], data["jobs"]
    arms = ("stateless", "hybrid") if policy is None else ("index", "candidate")
    require(0 < len(jobs) <= 128, "invalid_batch")
    if policy is not None:
        import astra.candidate_strategy  # Load outside the timed region.
    rows = []
    for sample, cap, arm in jobs:
        require(cap in (4, 12) and arm in arms and
                set(sample) == {"project", "query", "files", "route", "seed"}, "invalid_probe")
        result, target = _trial(sample, cap, arm, policy)
        shadow = None
        if target and arm == "hybrid":
            shadow, unused = _trial(sample, cap, arm, policy, target)
            require(not unused, "unmasked_intervention")
        rows.append([digest(sample, cap, arm), result, shadow])
    return rows


if __name__ == "__main__":
    def refuse(event, args):
        if event in ("socket.connect", "socket.bind", "subprocess.Popen", "os.system"):
            raise PermissionError()

    sys.addaudithook(refuse)
    print(json.dumps(_batch(json.loads(packet)), separators=(",", ":")))
