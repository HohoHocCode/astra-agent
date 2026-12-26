"""Closed experiment definitions, evidence admission and run ordering."""
from .analysis_evidence import collect
from .analysis_fixture import DEV, inputs
from .improvement_proposal import validate
from .protocol import require
from .self_analysis import review

BASELINE = "409b5a85c5f3d18e9c0601a15bab90f2e15991f5"
EXPERIMENT = "X01"
PROPOSAL = "IMP-2537e92dc005437c"
EVIDENCE = ("668bf3c4513ae5f8", "6e52a3c979c8270e", "bf074b2a6785cb22")
CANDIDATE = "ROUTE_CONSISTENCY_V1"
CANDIDATES = ("NO_OP", "CONTROLLED_REGRESSION", CANDIDATE)


def require_candidate(name):
    require(type(name) is str and name in CANDIDATES, "unknown_candidate")
    return name


def _spec():
    # Fresh JSON values keep the registration independent of mutable reports.
    return {
        "experiment_id": EXPERIMENT, "proposal_id": PROPOSAL,
        "baseline_revision": BASELINE, "candidate_id": CANDIDATE,
        "cap": 4, "regression_cap": 12, "evidence": list(EVIDENCE),
        "accept": {"minimum_correct_gains": 1, "minimum_calls_saved_both_correct": 0,
                   "maximum_lost_correct": 0, "maximum_lost_refusals": 0,
                   "maximum_false_completions": 0, "maximum_helpful_suppressed": 0,
                   "maximum_protected_evidence_lost": 0},
    }


def catalog():
    """List inert registrations without collecting evidence or preparing a run."""
    return {"experiments": [_spec()], "candidates": list(CANDIDATES)}


def _replay():
    require("A09" in DEV, "invalid_experiment_split")
    rows = []
    for variant in range(3):
        batch = collect(*inputs("A09", variant))
        require(len(batch) == 4 and len({(r.project, r.task) for r in batch}) == 1
                and {(r.day, r.cap) for r in batch} == {(1, 4), (7, 4), (1, 12), (7, 12)},
                "incomplete_experiment_history")
        rows.extend(batch)

    # Observation IDs bind the task, day, budget and snapshot. Outcomes must
    # be reproduced separately because the IDs alone cannot prove a loss.
    cited = [r for r in rows if r.day == 1 and r.cap == 4]
    require(sorted(r.ref for r in cited) == list(EVIDENCE)
            and all(r.hybrid.applied and r.hybrid.status == "budget_exhausted"
                    and r.hybrid.calls == 4 and r.masked and r.masked.verified
                    and r.masked.calls == 4 for r in cited), "experiment_evidence_mismatch")
    return review(rows)


def admit(experiment=EXPERIMENT, *, proposal=None, revision=BASELINE):
    """Rebuild the historical proposal before comparing any supplied data."""
    require(type(experiment) is str and experiment == EXPERIMENT, "unknown_experiment")
    require(type(revision) is str and revision == BASELINE, "baseline_mismatch")
    result = _replay()
    matches = [p for p in result["proposals"] if p["id"] == PROPOSAL]
    findings = [f for f in result["patterns"] if f["cause"] == "MEMORY_INTERFERENCE"
                and f["cap"] == 4 and f["comparison"] == "masked"]
    require(len(matches) == len(findings) == 1, "unregistered_proposal")
    expected, finding = matches[0], findings[0]
    validate(expected, finding)
    spec = _spec()
    require(expected["evidence"] == spec["evidence"]
            and expected["experiment"]["accept"] == spec["accept"],
            "experiment_contract_mismatch")
    if proposal is not None:
        validate(proposal, finding)
    return {**spec, "replayed": len(expected["evidence"])}


_STAGES = ("REGISTERED", "VALIDATED", "PREFLIGHT", "PREPARED", "BASELINE_RUNNING",
           "CANDIDATE_RUNNING", "EVALUATING", "ROLLBACK", "CLEANUP", "REPORTED")


class Lifecycle:
    """Record transitions only. The runner owns resource checks and cleanup."""

    def __init__(self):
        self._history = ["REGISTERED"]

    @property
    def state(self):
        return self._history[-1]

    @property
    def history(self):
        return self._history.copy()

    def step(self, state):
        current = self.state
        if current == "INTERRUPTED":
            allowed = ("ROLLBACK",)
        elif current == "REJECTED":
            allowed = ("REPORTED",)
        else:
            i = _STAGES.index(current)
            allowed = _STAGES[i+1:i+2]
            if current in ("REGISTERED", "VALIDATED", "PREFLIGHT"):
                allowed += ("REJECTED", "INTERRUPTED")
            elif current in ("PREPARED", "BASELINE_RUNNING", "CANDIDATE_RUNNING", "EVALUATING"):
                allowed += ("ROLLBACK", "INTERRUPTED")
        require(type(state) is str and state in allowed, "invalid_experiment_transition")
        self._history.append(state)
        return state
