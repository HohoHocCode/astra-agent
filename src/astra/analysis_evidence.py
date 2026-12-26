"""Structured, task-local measurements. No query, source, label or payload survives."""
from dataclasses import asdict, dataclass
from math import isfinite
from time import perf_counter

from .analysis_probe import series
from .evidence import ref_for
from .memory_retrieval import preflight
from .memory_schema import digest
from .plan_schema import MAX_REVISIONS, TOOL_BYTES
from .planning_engine import execute
from .planning_eval import audit
from .protocol import require
from .relevance import Search
from .repository_index import RepositoryIndex
from .task_understanding import understand

SCHEMA = "astra.analysis.v1"
ARMS = ("stateless", "hybrid", "quality")
CONTROLS = ("masked", "alternate", "symbol", "scope_witness")
STOPS = ("budget_exhausted", "insufficient_evidence", "no_progress", "unsafe_task")


@dataclass(frozen=True)
class Result:
    status: str
    calls: int
    revisions: int
    verified: bool
    applied: bool
    recovered: bool
    elapsed_ms: float

    def __post_init__(self):
        require(self.status in ("completed", *STOPS)
                and all(type(v) is bool for v in (self.applied, self.recovered, self.verified))
                and self.verified == (self.status == "completed")
                and type(self.calls) is int and 0 <= self.calls <= 12
                and type(self.revisions) is int and 0 <= self.revisions <= MAX_REVISIONS
                and (not self.recovered or self.applied and self.verified and self.revisions)
                and (self.status != "unsafe_task" or not self.calls and not self.applied and not self.revisions)
                and type(self.elapsed_ms) in (float, int)
                and isfinite(self.elapsed_ms) and self.elapsed_ms >= 0, "invalid_analysis_result")

    @classmethod
    def read(cls, row):
        return cls(*(row[k] for k in ("status", "calls", "revisions", "verified",
                                      "applied", "recovered", "elapsed_ms")))


@dataclass(frozen=True)
class Observation:
    project: str
    task: str
    snapshot: str
    intent: str
    day: int
    cap: int
    ranking: str
    stale: bool
    overflow: bool
    stateless: Result
    hybrid: Result
    quality: Result
    masked: Result | None
    alternate: Result | None
    symbol: Result | None
    scope_witness: Result | None

    def __post_init__(self):
        require(all(type(s) is str and len(s) == 16 and all(c in "0123456789abcdef" for c in s)
                    for s in (self.project, self.task, self.snapshot))
                and self.intent in ("trace_execution", "unsafe")
                and type(self.day) is int and self.day in (1, 7)
                and type(self.cap) is int and self.cap in (4, 12)
                and self.ranking in ("single", "tied", "ranked")
                and type(self.stale) is bool and type(self.overflow) is bool, "invalid_observation")
        require(all(isinstance(getattr(self, a), Result) for a in ARMS)
                and all(isinstance(r, Result) and r.calls <= self.cap for r in self.results())
                and (self.masked is not None) == self.hybrid.applied
                and (not self.masked or not self.masked.applied)
                and (not self.overflow or self.scope_witness and self.symbol)
                and not (self.stale and self.hybrid.applied), "unmatched_evidence")
        require(all((r.status == "unsafe_task") == (self.intent == "unsafe") for r in self.results())
                and not self.stateless.applied
                and not (self.quality.applied and not self.hybrid.applied)
                and all(not getattr(self, k).applied for k in CONTROLS if getattr(self, k)),
                "critical_policy_mismatch")

    def results(self):
        return [getattr(self, k) for k in (*ARMS, *CONTROLS) if getattr(self, k) is not None]

    @property
    def identity(self):
        return (self.project, self.task, self.day, self.cap)

    @property
    def ref(self):
        return digest(SCHEMA, self.identity, self.snapshot)[:16]

    def public(self):
        return {"schema": SCHEMA, "ref": self.ref, "planner": "adaptive", **asdict(self)}


class _Intervention:
    """Replace only the first traversal choice, or narrow the scope of reads."""
    def __init__(self, mode):
        self.mode = mode
        self.changed = False
        self.size = preflight()

    def reorder(self, catalog, choices):
        if not self.changed and self.mode == "alternate" and len(choices) == 2:
            self.changed = True
            return choices[::-1]
        return choices

    def narrow(self, catalog, ref):
        return self.mode == "symbol" or self.size.narrow(catalog, ref)


def _control(engine, query, cap, mode):
    start = perf_counter()
    advice = _Intervention(mode)
    report = execute(engine, query, "adaptive", cap, advice=advice)
    audit(report, engine, cap)
    require(mode != "alternate" or advice.changed, "missing_alternate")
    overflow = any(o["status"] == "output_limit" for o in report["observations"])
    return (Result(report["status"], report["calls"], report["revisions"], report["verified"],
                   False, False, (perf_counter()-start)*1000), overflow)


def _measure(sample, day, cap, rows):
    project, files, query = sample
    engine = Search(RepositoryIndex(files))
    goal = understand(query)
    scores = {r.path: r.score for r in engine.rank(query)}
    choices = [(ref_for(path, s.name), scores.get(path, 0))
               for path, symbols in engine.index.symbols.items() for s in symbols
               if goal.traversal and s.name == goal.anchors[0]]
    require(len(choices) <= 2, "unregistered_ambiguity")
    ranking, overflow = "single", False
    alternate = symbol = witness = None
    if len(choices) == 2:
        ranking = "tied" if choices[0][1] == choices[1][1] else "ranked"
        if not rows["hybrid"]["applied"]:
            alternate, _ = _control(engine, query, cap, "alternate")
    if any(len(body.encode()) > TOOL_BYTES * .75 for body in files.values()):
        witness, overflow = _control(engine, query, cap, "scope_witness")
        base = rows["stateless"]
        require((witness.status, witness.calls, witness.revisions) ==
                (base["status"], base["calls"], base["revisions"]), "unstable_observation")
        if overflow:
            symbol, _ = _control(engine, query, cap, "symbol")
    engine.index.assert_same(files)
    return Observation(digest(project)[:16], digest(project, query)[:16], engine.index.digest[:16],
                       goal.intent, day, cap, ranking, rows["hybrid"]["stale"], overflow,
                       *(Result.read(rows[a]) for a in ARMS),
                       Result.read(rows["masked"]) if rows["masked"] else None,
                       alternate, symbol, witness)


def collect(samples, route):
    """Collect both budgets independently. No dossier identity enters the trace."""
    rows = []
    for cap in (4, 12):
        blocks = series(samples, route, cap)
        for day, sample, block in zip((1, 7), samples, blocks, strict=True):
            rows.append(_measure(sample, day, cap, block))
    return rows
