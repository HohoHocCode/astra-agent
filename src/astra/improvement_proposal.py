"""Closed, review-only experiment descriptions built from supported findings."""
from collections.abc import Mapping
from dataclasses import dataclass
import re

from .memory_schema import digest
from .plan_schema import CONTEXT, MAX_CALLS, MAX_REVISIONS
from .protocol import require

SCHEMA = "astra.proposal.v1"


@dataclass(frozen=True)
class Template:
    family: str
    hypothesis: str
    alternative: str
    counter_evidence: str
    change: str
    risk: str
    cost: str


# The competing explanations and disconfirming observations are checks to make,
# never additional claims about which events occurred in a recorded trace.
_TEMPLATES = {
    "RETRIEVAL_ERROR": Template(
        "retrieval", "A distracting path match may outrank the relevant definition.",
        "Equal scores may leave candidate order to the tie breaker.",
        "Check for equal scores or a reversed order that still fails to improve the result.",
        "Compare reduced path weight for ambiguous starting symbols at the same retrieval depth.",
        "Relevant indirect dependencies could lose priority.", "One extra ranking pass."),
    "PLANNING_ERROR": Template(
        "planning", "The investigation schedules a prerequisite too late.",
        "The prerequisite may be unavailable even at the first step.",
        "Check whether resolving prerequisites first still fails on the same task.",
        "Compare a dependency-first order with the recorded step order.",
        "Deferring direct reads could delay simple answers.", "One extra plan ordering pass."),
    "ROUTING_ERROR": Template(
        "candidate_selection", "An ambiguous starting symbol leads to a dead end.",
        "The intended destination may be unreachable from every candidate.",
        "Check whether the alternate starting definition also leads to a dead end.",
        "Compare an existing edge check before tie breaking with current candidate ordering.",
        "A valid unusual route might be ranked lower.", "One index lookup per ambiguous choice."),
    "MEMORY_INTERFERENCE": Template(
        "memory", "Recalled advice may displace a more useful first choice.",
        "The same branch may fail without the suggestion.",
        "Check for losses with the matched suggestion hidden and size checks preserved.",
        "Compare a consistency check before reordering with the current recall policy.",
        "The filter might suppress a useful route.", "One check per recalled route."),
    "BUDGET_EXHAUSTION": Template(
        "planning", "The remaining call budget may be too small for the required chain depth.",
        "An avoidable intermediate lookup could account for the extra call.",
        "Check whether even the shortest verified chain exceeds the cap under both schedules.",
        "Compare a direct chain plan with the recorded schedule at the same cap.",
        "A direct route might omit a necessary exploration step.", "One depth estimate per plan."),
    "CONTEXT_PRESSURE": Template(
        "context", "An overly broad read may crowd out required evidence.",
        "The individual definition may itself exceed the byte limit.",
        "Check whether a symbol-only response also exceeds the limit.",
        "Compare symbol-first reads with the current scope choice at the same byte ceiling.",
        "A narrow excerpt might omit necessary context.", "One size check per candidate read."),
    "STALE_EVIDENCE": Template(
        "memory", "An observation may no longer apply after a snapshot change.",
        "The same problem may persist on a fresh snapshot without history.",
        "Check whether fresh evidence alone reproduces the failure.",
        "Compare fresh candidate discovery after drift with current fallback. Keep snapshot checks.",
        "Unchanged useful evidence could be skipped.", "One compatibility check per lookup."),
    "RECOVERY_OVERHEAD": Template(
        "recovery", "A late branch replacement may repeat unnecessary reads.",
        "All verified paths may require the additional reads.",
        "Compare successful paths that follow the first viable route directly.",
        "Compare earlier dead-end detection with current bounded replanning.",
        "Early abandonment could discard a viable branch.", "One edge check per attempted branch."),
    "VERIFICATION_FAILURE": Template(
        "verification", "A required evidence link may be missing before final review.",
        "The task may have no verifiable path in this snapshot.",
        "Check for complete source links on failed runs before proposing more collection.",
        "Compare an earlier link completeness check while keeping final verification mandatory.",
        "Repeated checks may delay completion.", "One extra audit of the evidence chain."),
    "STORAGE_OVERHEAD": Template(
        "storage", "Routine writes may consume time without adding independent evidence.",
        "The same delay may occur with storage disabled.",
        "Check whether the planner alone accounts for the observed delay.",
        "Compare selective admission on disposable copies with recording every observation.",
        "Omitted ordinary rows can leave gaps in the audit trail.", "Two temporary store replays."),
}


def _experiment(cap, losses):
    return {
        "cases": ["matched reproductions", "unseen project variant", "clean and refusal controls"],
        "controls": ["snapshot", "goal", "starting evidence", "tool limits", "verification rules"],
        "limits": {"calls": cap, "context_bytes": CONTEXT, "revisions": MAX_REVISIONS,
                   "job_mib": 200, "sequential": True, "model_loaded": False},
        "metrics": ["paired_correct_gains", "lost_correct", "lost_refusals", "false_completions",
                    "calls_saved_both_correct", "revisions", "helpful_suppressed",
                    "protected_evidence_lost", "total_ms_including_controls", "peak_job_mib"],
        "accept": {"minimum_correct_gains": int(losses > 0),
                   "minimum_calls_saved_both_correct": int(losses == 0),
                   "maximum_lost_correct": 0, "maximum_lost_refusals": 0,
                   "maximum_false_completions": 0, "maximum_helpful_suppressed": 0,
                   "maximum_protected_evidence_lost": 0},
        "reject": "Reject any missed gate, changed permission, budget overrun or unmatched pair.",
        "rollback": "Discard the disposable candidate and retain the original baseline and evidence.",
    }


def build(finding):
    """Only the internal evidence collector establishes provenance and independence."""
    if not isinstance(finding, Mapping) or finding.get("status") != "SUPPORTED":
        return None
    cause, refs = finding.get("cause"), finding.get("evidence")
    if type(cause) is not str or cause not in _TEMPLATES or finding.get("control") is not True:
        return None
    if (type(refs) is not list or not 3 <= len(refs) <= 256
            or not all(type(r) is str and re.fullmatch("[0-9a-f]{16}", r) for r in refs)
            or len(set(refs)) != len(refs)):
        return None
    values = [finding.get(k) for k in ("cap", "tasks", "projects", "losses", "wasted_calls")]
    if any(type(v) is not int or v < 0 for v in values):
        return None
    cap, tasks, projects, losses, calls = values
    if (cap not in (4, MAX_CALLS) or not 3 <= tasks <= len(refs) or not 2 <= projects <= tasks
            or not (losses or calls)):
        return None
    rule = _TEMPLATES[cause]
    proposal = {
        "schema": SCHEMA, "status": "PROPOSED", "review_required": True, "executable": False,
        "cause": cause, "family": rule.family, "priority": "P1" if losses else "P2" if calls >= tasks else "P3",
        "evidence": sorted(refs), "tasks": tasks, "projects": projects, "cap": cap,
        "losses": losses, "wasted_calls": calls, "control": True,
        "hypothesis": rule.hypothesis, "alternative": rule.alternative,
        "counter_evidence": rule.counter_evidence, "change": rule.change,
        "baseline": "Adaptive Hybrid at the reported cap on the same snapshot as each cited observation.",
        "cost": rule.cost, "risk": rule.risk, "reversible": True,
        "experiment": _experiment(cap, losses),
    }
    return {"id": "IMP-" + digest(SCHEMA, proposal)[:16], **proposal}


def _same(actual, expected):
    """Strict types also distinguish false from zero and true from one."""
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return (len(actual) == len(expected) and all(type(k) is str for k in actual)
                and actual.keys() == expected.keys()
                and all(_same(actual[k], v) for k, v in expected.items()))
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(_same(a, b) for a, b in zip(actual, expected))
    return actual == expected


def validate(proposal, finding):
    """Rebuild from the trusted finding, including every safety and resource field."""
    expected = build(finding)
    require(expected is not None and _same(proposal, expected), "invalid_proposal")
    return True
