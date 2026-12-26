"""Internal reason codes stay separate from the original public status."""
from .plan_schema import MAX_REVISIONS
from .planning_engine import LIMIT_ERRORS
from .protocol import require


def reason_code(raw, calls, cap, last_error=None):
    if raw == "budget_exhausted":
        if last_error == "output_limit":
            return "OUTPUT_LIMIT"
        require(calls == cap, "unexplained_budget_exhaustion")
        return "CALL_LIMIT"
    return raw.upper() if raw else None


def describe(report, raw, decisions):
    calls, cap = report["calls"], report["call_budget"]
    observed = report["observations"]
    last = observed[-1]["status"] if observed else None
    reason = reason_code(raw, calls, cap, last)
    expected = "budget_exhausted" if raw in LIMIT_ERRORS else raw or "completed"
    require(expected == report["status"], "recovery_status_mismatch")
    views = [d for d in decisions if d["reason"] == "insufficient_evidence"]
    viable = sum(any(p["feasible"] for p in d["points"]) for d in views)
    return dict(failure_reason=reason, calls_used=calls, calls_remaining=cap-calls,
                revisions_used=report["revisions"],
                revisions_remaining=MAX_REVISIONS-report["revisions"],
                dead_ends=len(views), opportunities=viable,
                competing=sum(sum(p["feasible"] for p in d["points"]) > 1 for d in views),
                no_feasible_route=bool(views and views[-1]["no_feasible_route"]
                                       and reason == "INSUFFICIENT_EVIDENCE"),
                retained=report["reused"], discarded=report["discarded"])
