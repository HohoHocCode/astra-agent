"""Two observation days on an isolated history. No labels or task keys enter the planner."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from .evidence import ref_for
from .experience_extractor import Experience, goal_id
from .experience_quality import attribute
from .lifecycle_fixture import CAPS, EPOCH
from .lifecycle_trial import probe
from .memory_policy import record
from .memory_schema import digest, rule_id
from .memory_session import MemorySession
from .memory_validation import oversized
from .protocol import require
from .relevance import Search
from .repository_index import RepositoryIndex
from .task_understanding import understand


def _seed(session, project, files, query, ref):
    """Inject one structurally eligible lesson in RAM. No learning run is implied."""
    index = RepositoryIndex(files)
    goal = understand(query)
    require(goal.traversal and type(ref) is str and
            any(ref == ref_for(path, symbol.name)
                for path, symbols in index.symbols.items() for symbol in symbols),
            "invalid_seed_route")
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
    return index.digest


def series(samples, route, cap):
    """Run two registered snapshots at one cap, optionally seeding an older route."""
    require(type(cap) is int and cap in CAPS, "invalid_budget")
    require(isinstance(samples, (tuple, list)) and len(samples) == 2 and
            all(isinstance(s, tuple) and len(s) == 3 for s in samples), "invalid_series")
    require(route is None or type(route) is str or
            (type(route) is tuple and len(route) == 4), "invalid_seed_route")
    observed, blocks = [], []
    with TemporaryDirectory(prefix="astra-analysis-") as tmp:
        with MemorySession(Path(tmp).resolve(strict=True), "session") as session:
            snapshot = None
            if route is not None:
                seed = (*samples[0], route) if type(route) is str else route
                snapshot = _seed(session, *seed)

            for day, (project, files, query) in zip((1, 7), samples, strict=True):
                engine = Search(RepositoryIndex(files))
                stale = snapshot is not None and snapshot != engine.index.digest
                large = any(oversized(engine.index, path) for path in files)

                def measure(arm, mask=None):
                    start = perf_counter()
                    row, used = probe(engine, query, project, cap, arm, session,
                                      EPOCH + day * 86400, observed, mask=mask)
                    row.update(elapsed_ms=(perf_counter() - start) * 1000, stale=stale,
                               oversized=large)
                    return row, used

                base, _ = measure("stateless")
                hybrid, target = measure("hybrid")
                quality, chosen = measure("quality")
                require(not chosen or chosen == target, "unexpected_intervention")
                masked = None
                if target:
                    masked, used = measure("hybrid", mask=target)
                    require(used is None, "unmasked_intervention")
                observed.append(attribute(quality, masked if chosen else None,
                                          applied=quality["applied"], recovered=quality["recovered"]))
                engine.index.assert_same(files)
                blocks.append({"stateless": base, "hybrid": hybrid, "quality": quality,
                               "masked": masked})
        require(session.cleanup_verified, "analysis_session_leak")
    return blocks
