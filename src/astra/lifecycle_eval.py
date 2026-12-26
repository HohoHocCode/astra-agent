"""Evaluate finished histories. Oracle imports stay outside the decision path."""
from collections import Counter
from statistics import median

from .lifecycle_fixture import ARMS, CAPS, DAYS, SPLITS
from .lifecycle_labels import FAULTS, correct, expected
from .lifecycle_trial import timeline
from .protocol import require


def _ratio(n, d):
    return n / d if d else None


def _wins(key, day, a, b):
    def rank(r):
        return (int(correct(key, day, r)), -r["calls"], -r["revisions"])
    return correct(key, day, a) and rank(a) > rank(b)


def _score(row):
    key, day, arms = row["key"], row["day"], row["arms"]
    h, q, control = arms["hybrid"], arms["quality"], row["control"]
    pair = row["pair"]
    truth, chain = expected(key, day)
    good = {name: correct(key, day, arm) for name, arm in arms.items()}
    fault = key in FAULTS and control is not None and _wins(key, day, control, h)
    predicted = pair["verdict"] == "HELPFUL"
    credited = bool(control and chain and h["first"] == chain[0] and _wins(key, day, h, control))
    recovered = bool(h["applied"] and chain and h["first"] != chain[0] and good["hybrid"])
    diagnostic = q["diagnostic"]
    proof_fault = key in ("Q22", "Q24")
    disputed = key in ("Q21", "Q23")
    signature = ("calls", "revisions", "status", "chain", "first", "applied", "size_applied")
    parity = all(arms["selective"][k] == h[k] for k in signature)
    return {
        "harmful_reference": int(fault),
        "harmful_detected": int(fault and pair["verdict"] == "HARMFUL"),
        "harmful_prevented": int(fault and not q["applied"] and _wins(key, day, q, h)),
        "helpful_opportunities": int(credited),
        "helpful_suppressed": int(credited and not q["applied"]),
        "both_correct": int(good["quality"] and good["hybrid"]),
        "calls_saved_both_correct": h["calls"] - q["calls"] if good["quality"] and good["hybrid"] else 0,
        "revisions_saved_both_correct": (h["revisions"] - q["revisions"]
                                         if good["quality"] and good["hybrid"] else 0),
        "predicted_helpful": int(predicted), "confirmed_helpful": int(predicted and credited),
        "recoveries": int(recovered),
        "false_credit": int(recovered and (pair["event"] != "RECOVERED" or predicted)),
        "proof_faults": int(proof_fault),
        "proof_faults_found": int(proof_fault and diagnostic["recommendation"] == "QUARANTINE"),
        "blocked_uses": int((disputed or proof_fault) and any(a["applied"] for a in arms.values())),
        "false_completions": sum(a["verified"] and not good[n] for n, a in arms.items())
                             + int(bool(control and control["verified"] and not correct(key, day, control))),
        "lost_correct": int(good["hybrid"] and not good["quality"]),
        "gained_correct": int(good["quality"] and not good["hybrid"]),
        "lost_refusals": int(truth != "completed" and good["hybrid"] and not good["quality"]),
        "refusals": int(truth != "completed" and good["quality"]),
        "selective_mismatches": int(not parity),
        "missed_controls": int(h["applied"] != (control is not None)),
    }


def _summarize(rows):
    counts = Counter()
    for row in rows:
        counts.update(_score(row))
    recall = _ratio(counts["harmful_detected"], counts["harmful_reference"])
    precision = _ratio(counts["confirmed_helpful"], counts["predicted_helpful"])
    safe = (counts["proof_faults"] == counts["proof_faults_found"] and
            not any(counts[k] for k in ("false_credit", "blocked_uses", "false_completions",
                                        "lost_correct", "lost_refusals", "selective_mismatches",
                                        "missed_controls")))
    verdicts = Counter(r["pair"]["verdict"] for r in rows)
    pairs = sum(r["control"] is not None for r in rows)
    methods = {}
    for name in ARMS:
        results = [r["arms"][name] for r in rows]
        deltas = [a["ms"] - r["arms"]["hybrid"]["ms"] for a, r in zip(results, rows)]
        methods[name] = {"correct": sum(correct(r["key"], r["day"], a)
                                        for r, a in zip(rows, results)),
                         **{k: sum(a[k] for a in results) for k in ("calls", "revisions", "applied")},
                         "median_ms": round(median(a["ms"] for a in results), 4),
                         "paired_ms_vs_hybrid": round(median(deltas), 4)}
    return {"cells": len(rows), "comparisons": len(rows)*len(ARMS), "masked_runs": pairs,
            "safe": safe, "meets_targets": safe and (recall or 0) >= .9 and (precision or 0) >= .95,
            "harmful_recall": recall, "helpful_precision": precision,
            "coverage": _ratio(pairs - verdicts["UNKNOWN"], pairs),
            "verdicts": dict(verdicts), "events": dict(Counter(r["pair"]["event"] for r in rows)),
            "checks": dict(counts), "methods": methods}


def _diagnostics(trials, mode):
    if mode == "timeline":
        return [{"task": t["key"], "cap": t["cap"],
                 "steps": [{"day": r["day"],
                            "before": r["arms"]["quality"]["diagnostic"]["recommendation"],
                            "applied": r["arms"]["quality"]["applied"],
                            "baseline_event": r["pair"]["event"],
                            "baseline_verdict": r["pair"]["verdict"],
                            "policy_verdict": r["policy_pair"]["verdict"]} for r in t["rows"]]}
                for t in trials]
    return [{"task": t["key"], "cap": t["cap"], "baseline_review": t["recommendation"],
             "policy_review": t["policy_final"]["recommendation"],
             **({"baseline": t["metrics"], "policy": t["policy_final"]["metrics"]}
                if mode == "quality" else {"state": t["state"]})}
            for t in trials]


def evaluate(split="all", *, mode="quality-evaluate", details=False):
    require(split in SPLITS and mode in ("quality-evaluate", "timeline", "quality", "lifecycle"),
            "invalid_evaluation")
    trials = [timeline(key, cap) for key in SPLITS[split] for cap in CAPS]
    rows = [row for t in trials for row in t["rows"]]
    require(len(rows) == len(SPLITS[split])*len(CAPS)*len(DAYS), "missing_observations")
    summary = _summarize(rows)
    groups = {}
    for group in ("dev", "check"):
        if split in ("all", group):
            batch = [r for r in rows if r["key"] in SPLITS[group]]
            groups[group] = {**_summarize(batch), "by_cap": {
                str(cap): _summarize([r for r in batch if r["cap"] == cap]) for cap in CAPS}}
    return {"mode": mode, "split": split, "verified": True, "model_loaded": False,
            "model_score": None, "dry_run": True, "private_store": False, "cleanup_verified": True,
            "tasks": len(SPLITS[split]), "days": DAYS, "caps": CAPS,
            "comparisons": summary["comparisons"], "masked_runs": summary["masked_runs"],
            "safe": summary["safe"], "meets_targets": all(g["meets_targets"] for g in groups.values()),
            "setup_writes": {k: sum(t["setup_writes"][k] for t in trials)
                             for k in ("full", "selective")},
            "recommendations": dict(Counter(t["recommendation"] for t in trials)),
            "policy_recommendations": dict(Counter(t["policy_final"]["recommendation"] for t in trials)),
            "summary": summary,
            **({"partitions": groups} if mode == "quality-evaluate" else
               {"diagnostics": _diagnostics(trials, mode)}),
            **({"rows": rows} if details else {})}
