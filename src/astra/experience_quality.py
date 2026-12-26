"""Pure, retrospective attribution. Nothing here grants permission to recall a hint."""
from collections import Counter
from collections.abc import Mapping

from .plan_schema import MAX_CALLS, MAX_REVISIONS
from .protocol import require


def _complete(row):
    """Validate a measurement independently of whether its task succeeded."""
    if not isinstance(row, Mapping):
        return False
    cap = row.get("cap", MAX_CALLS)
    return (type(cap) is int and 0 < cap <= MAX_CALLS
            and type(row.get("calls")) is int and 0 <= row["calls"] <= cap
            and type(row.get("revisions")) is int and 0 <= row["revisions"] <= MAX_REVISIONS
            and type(row.get("correct")) is bool and type(row.get("verified")) is bool
            and type(row.get("status")) is str and bool(row["status"]))


def attribute(with_hint, masked, *, applied, recovered):
    """Compare a single intervention. The caller matches task, snapshot, planner and cap."""
    require(type(applied) is bool and type(recovered) is bool, "invalid_application")
    event = "UNKNOWN" if applied else "NOT_APPLIED"
    pair = {"event": event, "verdict": event, "calls_saved": None, "revisions_saved": None,
            "failed": False}
    if not applied or not _complete(with_hint):
        return pair
    direct = with_hint["status"] == "completed" and with_hint["correct"] and with_hint["verified"]
    pair["event"] = "RECOVERED" if recovered else "DIRECT" if direct else "FAILED"
    pair["failed"] = not with_hint["correct"]
    if not _complete(masked) or with_hint.get("cap") != masked.get("cap"):
        return pair
    calls = masked["calls"] - with_hint["calls"]
    revisions = masked["revisions"] - with_hint["revisions"]
    pair.update(calls_saved=calls, revisions_saved=revisions)
    # A failed attempt can be cheap simply because it stopped early.
    if not with_hint["correct"] and not masked["correct"]:
        return pair
    change = (int(with_hint["correct"]) - int(masked["correct"])) or calls or revisions
    if change < 0:
        pair["verdict"] = "HARMFUL"
    elif change == 0:
        pair["verdict"] = "NEUTRAL"
    elif pair["event"] == "DIRECT":
        pair["verdict"] = "HELPFUL"
    return pair


def quality(pairs, *, origins, created, now, valid, compatible):
    """Summarize one strategy's history up to the caller's measurement horizon."""
    require(all(type(t) is int and t >= 0 for t in (created, now))
            and type(valid) is bool and type(compatible) is bool, "invalid_quality_inputs")
    sources = set()
    for origin in origins:
        require(type(origin) is str and origin, "invalid_origin")
        sources.add(origin)
    events, verdicts = Counter(), Counter()
    paired = calls = revisions = failures = 0
    for pair in pairs:
        events[pair["event"]] += 1
        verdicts[pair["verdict"]] += 1
        failures += int(pair["failed"])
        if pair["calls_saved"] is not None:
            paired += 1
            calls += pair["calls_saved"]
            revisions += pair["revisions_saved"]
    applications = sum(verdicts.values()) - verdicts["NOT_APPLIED"]
    evaluated = applications - verdicts["UNKNOWN"]
    return {"valid": valid, "compatible": compatible, "independent_support": len(sources),
            "age_days": max(0, now - created) // 86400, "clock_skew": now < created,
            "applications": applications, "not_applied": verdicts["NOT_APPLIED"],
            "direct": events["DIRECT"], "recovered": events["RECOVERED"], "failures": failures,
            "helpful": verdicts["HELPFUL"], "neutral": verdicts["NEUTRAL"],
            "harmful": verdicts["HARMFUL"], "unknown": verdicts["UNKNOWN"],
            "paired": paired, "calls_saved": calls, "revisions_saved": revisions,
            "evaluated": evaluated, "coverage": evaluated / applications if applications else None}


def recommend(metrics, state):
    """A dry-run recommendation. No rule can promote an inactive strategy."""
    if state != "ACTIVE":
        return {"ARCHIVED": "ARCHIVE", "STALE": "STALE", "DISPUTED": "SUSPEND",
                "CANDIDATE": "REVALIDATE", "VALIDATED": "REVALIDATE"}.get(state, "QUARANTINE")
    if not metrics["valid"]:
        return "QUARANTINE"
    if not metrics["compatible"]:
        return "STALE"
    if metrics["harmful"] and not metrics["helpful"]:
        return "ARCHIVE" if metrics["harmful"] >= 2 else "SUSPEND"
    if metrics["clock_skew"] or metrics["age_days"] >= 30:
        return "REVALIDATE"
    if metrics["helpful"] and not metrics["harmful"]:
        return "KEEP"
    return "MONITOR"
