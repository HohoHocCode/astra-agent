"""Immutable plans. Execution state, tool responses and evidence live outside the plan."""
from dataclasses import asdict, dataclass
from .task_understanding import Goal

VERSION = "astra.plan.v1"
MAX_STEPS, MAX_CALLS, MAX_ATTEMPTS, MAX_REVISIONS = 12, 12, 2, 2
CONTEXT, TOOL_BYTES, SECONDS = 65536, 16384, 60
CONTRACTS = {"rank_files": "ranked_paths", "search_symbols": "matching_definitions",
             "read_scope": "source_and_edges", "read_symbol": "source_and_edges",
             "verify": "objective_proof"}
READS = ("read_scope", "read_symbol")


@dataclass(frozen=True)
class Step:
    id: str
    objective: str
    action: str
    depends_on: tuple[str, ...]
    required_evidence: str
    branch: int = 0
    hop: int = 0
    attempt: int = 1


@dataclass(frozen=True)
class Plan:
    goal: Goal
    steps: tuple[Step, ...]
    version: str = VERSION
    permissions: tuple[str, ...] = ("read_only",)

    def wire(self):
        return asdict(self)
