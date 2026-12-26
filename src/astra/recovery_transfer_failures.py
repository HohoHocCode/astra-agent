"""Failure observations on the host. Never send an answer back to a worker."""
from collections import Counter

from .protocol import require

CODES = {
    "F01": "call limit", "F02": "attempt limit", "F03": "revision limit",
    "F04": "unselected indirect alternative", "F05": "ambiguous target scan",
    "F06": "different winning retry", "F07": "unselected middle point",
    "F08": "lost deeper solution", "F09": "insufficient evidence",
    "F10": "unclassified",
}
_STOPS = {"CALL_LIMIT": "F01", "ATTEMPT_LIMIT": "F02", "REVISION_LIMIT": "F03",
          "INSUFFICIENT_EVIDENCE": "F09"}


def indicators(decisions, reads, accepted, signal):
    """Route compatibility is weaker than a demonstrated recovery at the same cap."""
    indirect = middle = False
    for d in decisions:
        if not d["eligible"]:
            continue
        points = d["points"]
        for i, p in enumerate(points):
            if not p["feasible"] or d["chosen"] == p["step"]:
                continue
            require(all(s in reads for s in p["retained"]), "unknown_transfer_prefix")
            prefix = [reads[s] for s in p["retained"]] + [p["next"]]
            for route in accepted:
                if route[:len(prefix)] != prefix or len(route)-p["hop"] > d["remaining_calls"]:
                    continue
                middle |= 0 < i < len(points)-1
                indirect |= (i == 0 and d["checks"] == 2 and not d["edges"][0]
                             and len(route) > len(prefix)+1)
    return dict(indirect=indirect, middle=middle, ambiguous=bool(signal and signal[2] > 1))


def witnesses(pair):
    return [a for a in ("adaptive", "shallow", "budget") if pair[a]["correct"]
            and pair[a]["status"] == "completed" and pair[a]["protected"]]


def classify(pair, facts):
    row, info = pair["r01"], facts["r01"]
    require(not row["correct"], "unexpected_transfer_success")
    alternatives = witnesses(pair)
    codes = []
    if row["reason"] in _STOPS:
        codes.append(_STOPS[row["reason"]])
    for condition, code in ((info["indirect"], "F04"), (info["ambiguous"], "F05"),
                            (any(facts[a]["choices"] != info["choices"] for a in alternatives),
                             "F06"), (info["middle"], "F07"),
                            (info["changed"] and "adaptive" in alternatives, "F08")):
        if condition:
            codes.append(code)
    return dict(key=row["key"], cap=row["cap"], codes=codes or ["F10"],
                reason=row["reason"], witnesses=alternatives, preventable=bool(alternatives))


def summarize(items):
    cases = [classify(pair, facts) for pair, facts in items if not pair["r01"]["correct"]]
    counts = Counter(code for case in cases for code in case["codes"])
    return dict(count=len(cases), cases=cases, counts={k: counts[k] for k in CODES},
                preventable=sum(case["preventable"] for case in cases))
