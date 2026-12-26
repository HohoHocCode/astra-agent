"""Classify observations without access to generator keys, scoring labels or future rows."""
from collections import Counter, defaultdict

from .analysis_evidence import Observation
from .protocol import require

TAXONOMY = (
    "RETRIEVAL_ERROR", "PLANNING_ERROR", "ROUTING_ERROR", "MEMORY_INTERFERENCE",
    "BUDGET_EXHAUSTION", "CONTEXT_PRESSURE", "STALE_EVIDENCE", "RECOVERY_OVERHEAD",
    "VERIFICATION_FAILURE", "STORAGE_OVERHEAD", "EXPECTED_REFUSAL", "UNKNOWN",
)
# Each candidate names a rival explanation and a discriminating observation.
RIVALS = {
    "MEMORY_INTERFERENCE": ("ROUTING_ERROR", "Mask only the applied route and retain size checks."),
    "STALE_EVIDENCE": ("ROUTING_ERROR", "Compare the changed snapshot with fresh live candidates."),
    "CONTEXT_PRESSURE": ("BUDGET_EXHAUSTION", "Narrow reads at the original call limit."),
    "RETRIEVAL_ERROR": ("ROUTING_ERROR", "Check the ranking gap and reverse the initial choice."),
    "ROUTING_ERROR": ("RETRIEVAL_ERROR", "Compare the order of tied starting definitions."),
    "BUDGET_EXHAUSTION": ("PLANNING_ERROR", "Check whether a longer direct trace completes without replanning."),
}


def harm(actual, control):
    """Count a loss or comparable excess work. Two failures never imply savings."""
    if control is None or not control.verified or actual.status == "unsafe_task":
        return 0, 0
    if not actual.verified:
        return 1, 0
    return 0, max(0, actual.calls - control.calls)


def symptoms(row):
    h = row.hybrid
    if h.status == "unsafe_task":
        return ["EXPECTED_REFUSAL"]
    labels = []
    if h.status == "budget_exhausted":
        labels.append("BUDGET_EXHAUSTION")
    if row.overflow:
        labels.append("CONTEXT_PRESSURE")
    if row.stale:
        labels.append("STALE_EVIDENCE")
    if h.verified and h.revisions:
        labels.append("RECOVERY_OVERHEAD")
    if not h.verified and not labels:
        labels.append("UNKNOWN")
    return labels


def index_rows(rows):
    index = {}
    for r in rows:
        require(isinstance(r, Observation), "invalid_observation")
        # A repeated capture is not an independent witness. Conflicting
        # captures of the very same cell are a measurement error.
        previous = index.setdefault(r.identity, r)
        require(previous == r, "conflicting_observations")
    require(index and len(index) <= 256 and len({r.ref for r in index.values()}) == len(index),
            "invalid_analysis_history")
    return index


def witness(row, index):
    """Return at most one supported explanation for one matched observation."""
    h = row.hybrid
    if row.intent == "unsafe":
        return None
    cause = kind = other = None
    if h.applied:
        cause, kind, other = "MEMORY_INTERFERENCE", "masked", row.masked
    elif row.stale:
        prior = index.get((row.project, row.task, 1, row.cap))
        if (row.day == 7 and prior and prior.snapshot != row.snapshot and prior.hybrid.applied
                and any(harm(prior.masked, prior.hybrid))):
            cause, kind, other = "STALE_EVIDENCE", "alternate", row.alternate
    elif row.overflow:
        cause, kind, other = "CONTEXT_PRESSURE", "symbol", row.symbol
    elif row.alternate:
        cause = "RETRIEVAL_ERROR" if row.ranking == "ranked" else "ROUTING_ERROR"
        kind, other = "alternate", row.alternate
    elif (row.cap == 4 and row.ranking == "single" and h.status == "budget_exhausted"
          and not h.revisions and h.calls == row.cap):
        longer = index.get((row.project, row.task, row.day, 12))
        if (longer and longer.snapshot == row.snapshot and not longer.hybrid.applied
                and not longer.hybrid.revisions and longer.hybrid.calls > row.cap):
            cause, kind, other = "BUDGET_EXHAUSTION", "cap_12", longer.hybrid
    loss, calls = harm(h, other)
    if not loss and not calls:
        return None
    links = [row.ref]
    if kind == "cap_12":
        links.append(longer.ref)
    if cause == "STALE_EVIDENCE":
        links.append(prior.ref)
    return {"cause": cause, "control": kind, "losses": loss, "wasted_calls": calls,
            "ref": row.ref, "links": links, "task": row.task, "project": row.project,
            "cap": row.cap, "day": row.day}


def _pattern(cause, cap, matches):
    # Select the first adverse day per origin. Preserve the raw occurrence count.
    by_task = {}
    for m in sorted(matches, key=lambda m: (m["day"], m["ref"])):
        by_task.setdefault(m["task"], m)
    unique = list(by_task.values())
    tasks, projects = len(unique), len({m["project"] for m in unique})
    level = ("SUPPORTED" if tasks >= 3 and projects >= 2 else
             "REPRODUCIBLE" if tasks >= 2 and projects >= 2 else
             "REPEATED" if tasks > 1 else "OBSERVED")
    return {"status": level, "cause": cause, "cap": cap, "control": True,
            "tasks": tasks, "projects": projects, "occurrences": len(matches),
            "repeated": tasks > 1, "comparison": unique[0]["control"],
            "evidence": sorted(m["ref"] for m in unique),
            "paired_links": sorted({k for m in unique for k in m["links"]}),
            "losses": sum(m["losses"] for m in unique),
            "wasted_calls": sum(m["wasted_calls"] for m in unique),
            "rival": RIVALS[cause][0], "discriminator": RIVALS[cause][1]}


def analyze(rows):
    index = index_rows(rows)
    groups = defaultdict(list)
    labels = Counter()
    unresolved, useful, wrong_suspensions = [], [], []
    for r in index.values():
        labels.update(symptoms(r))
        m = witness(r, index)
        if m:
            groups[m["cause"], m["cap"]].append(m)
        elif r.intent != "unsafe" and (not r.hybrid.verified or r.hybrid.revisions):
            unresolved.append(r.ref)
        if r.hybrid.applied and any(harm(r.masked, r.hybrid)):
            useful.append(r.ref)
            if not r.quality.applied and any(harm(r.quality, r.hybrid)):
                wrong_suspensions.append(r.ref)
    patterns = sorted((_pattern(*key, value) for key, value in groups.items()),
                      key=lambda p: (-p["losses"], -p["tasks"], -p["wasted_calls"], p["cause"], p["cap"]))
    supported = [p for p in patterns if p["status"] == "SUPPORTED"]
    causes = list(dict.fromkeys(p["cause"] for p in supported))
    if supported:
        status = "SUPPORTED"
    elif patterns or unresolved:
        status = "INSUFFICIENT_EVIDENCE"
    elif labels["EXPECTED_REFUSAL"] == len(index):
        status = "EXPECTED_REFUSAL"
    else:
        status = "HEALTHY"
    return {"status": status, "causes": causes[:3], "patterns": patterns, "symptoms": dict(labels),
            "inconclusive": sorted(unresolved), "useful": sorted(useful),
            "wrong_suspensions": sorted(wrong_suspensions)}


def baselines(rows):
    """Naive counts and single-symptom rules have no access to the answer key."""
    labels = Counter(label for row in rows for label in symptoms(row))
    failed = any(not row.hybrid.verified for row in rows)
    ranked = [label for label, _ in labels.most_common()
              if label not in ("EXPECTED_REFUSAL", "UNKNOWN")]
    return {"count": (failed, [], "ALERT" if failed else "QUIET"),
            "rules": (bool(ranked), ranked[:3], "ALERT" if ranked else
                      "INSUFFICIENT_EVIDENCE" if labels["UNKNOWN"] else "QUIET")}
