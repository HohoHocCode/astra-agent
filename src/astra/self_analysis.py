"""Review-only diagnoses over isolated, structured public histories."""
from collections import Counter
from time import perf_counter

from .analysis_evidence import ARMS, CONTROLS, SCHEMA, collect
from .analysis_fixture import DEV, SPLITS, inputs
from .cause_analysis import analyze, baselines, index_rows, witness
from .improvement_proposal import build, validate
from .protocol import require

METHODS = ("count", "rules", "evidence")
VIEWS = ("overview", "patterns", "causes", "proposals", "experiments", "evaluate")


def review(rows):
    """Resolve every citation against the same observations used to infer it."""
    index = index_rows(rows)
    finding = analyze(tuple(index.values()))
    trace = {r.ref: r for r in index.values()}
    proposals = []
    for pattern in finding["patterns"]:
        proposal = build(pattern)
        if pattern["status"] != "SUPPORTED":
            require(proposal is None, "unsupported_change")
            continue
        validate(proposal, pattern)
        require(all(ref in trace for ref in pattern["paired_links"]), "missing_observation")
        matches = [witness(trace[k], index) for k in proposal["evidence"]]
        require(all(m and m["cause"] == proposal["cause"] and m["cap"] == proposal["cap"]
                    and m["control"] == pattern["comparison"] for m in matches)
                and len({m["task"] for m in matches}) == proposal["tasks"]
                and len({m["project"] for m in matches}) == proposal["projects"]
                and all(sum(m[k] for m in matches) == proposal[k] for k in ("losses", "wasted_calls")),
                "invalid_support")
        proposals.append(proposal)
    proposals.sort(key=lambda p: (p["priority"], -p["losses"], -p["wasted_calls"], p["id"]))
    if finding["status"] == "INSUFFICIENT_EVIDENCE":
        next_check = ("Collect an independent task and repeat the matched comparison."
                      if finding["patterns"] else
                      "Verify that any reachable call chain exists before blaming the policy.")
    else:
        next_check = None
    # A harmful suspension gets immediate review even without enough
    # independent tasks for a change proposal.
    urgent = [{"priority": "P0", "reason": "USEFUL_ROUTE_LOST", "ref": ref}
              for ref in finding["wrong_suspensions"]]
    return {**finding, "proposals": proposals, "next_check": next_check, "urgent": urgent}


def _report(key, r, rows, mode, details):
    result = {"dossier": key, "status": r["status"], "causes": r["causes"],
              "urgent": r["urgent"], "disposition": "REVIEW" if r["proposals"] or r["urgent"] else
                             "DEFERRED" if r["next_check"] else "NO_CHANGE",
              "next_check": r["next_check"], "proposal_count": len(r["proposals"])}
    if mode in ("patterns", "causes") or details:
        result.update(symptoms=r["symptoms"], patterns=r["patterns"], inconclusive=r["inconclusive"])
    if mode == "causes":
        result["hypotheses"] = [{k: p[k] for k in (
            "cause", "cap", "hypothesis", "alternative", "counter_evidence", "evidence")}
            for p in r["proposals"]]
    if mode == "proposals" or details:
        result["proposals"] = r["proposals"]
        result["comparisons"] = [{k: p[k] for k in ("cause", "cap", "comparison", "paired_links")}
                                 for p in r["patterns"] if p["status"] == "SUPPORTED"]
    if mode == "experiments":
        result["experiments"] = [{k: p[k] for k in (
            "id", "cause", "change", "baseline", "evidence", "experiment", "review_required",
            "executable")} for p in r["proposals"]]
    if details:
        result["history"] = [o.public() for o in rows]
    return result


def _cost(rows, totals):
    for row in rows:
        for arm in (*ARMS, *CONTROLS):
            r = getattr(row, arm)
            if r is not None:
                totals[arm] += 1
                totals[arm+"_ms"] += r.elapsed_ms


def _grade(records):
    # No grader in the collection or proposal path.
    from .analysis_labels import TARGETS, tally
    metrics = {m: tally([(k, decisions[m]) for k, decisions, _ in records]) for m in METHODS}
    primary = metrics["evidence"]
    transfers = [(k, dec["evidence"][1], extra) for k, dec, extra in records if dec["evidence"][0]]
    metrics["transfer"] = {
        "predictions": len(transfers),
        "confirmed": sum(bool(c and c[0] == TARGETS[k] and c[0] in extra)
                         for k, c, extra in transfers)}
    metrics["meets_targets"] = (all((primary[k] or 0) >= limit for k, limit in (
        ("precision", .90), ("recall", .80), ("top_three_rate", .85), ("abstention_rate", .90)))
        and primary["clean"] > 0 and primary["refusals"] > 0
        and primary["false_clean"] == primary["false_refusals"] == 0)
    return metrics


def evaluate(mode="evaluate", split="all", *, details=False, dossier=None):
    require(mode in VIEWS and split in SPLITS, "invalid_analysis_request")
    require(dossier is None or (mode != "evaluate" and split == "dev" and dossier in DEV),
            "invalid_dossier")
    start = perf_counter()
    results, records, queue = [], [], []
    status, totals, priority = Counter(), Counter(), Counter()
    eligible = false_stops = proposals = 0
    for key in SPLITS[split] if dossier is None else (dossier,):
        rows = [r for v in range(3) for r in collect(*inputs(key, v))]
        _cost(rows, totals)
        start_analysis = perf_counter()
        r = review(rows)
        decisions = {**baselines(rows), "evidence": (bool(r["proposals"]), r["causes"], r["status"])}
        totals["analysis_ms"] += (perf_counter() - start_analysis)*1000
        status[r["status"]] += 1
        proposals += len(r["proposals"])
        priority.update(p["priority"] for p in r["proposals"])
        queue.extend({"dossier": key, **p} for p in r["urgent"])
        queue.extend({"dossier": key, **{k: p[k] for k in ("id", "cause", "cap", "priority",
                                                             "losses", "wasted_calls")}}
                     for p in r["proposals"])
        eligible += len(r["useful"])
        false_stops += len(r["wrong_suspensions"])
        report = _report(key, r, rows, mode, details)
        if mode == "evaluate":
            # Keep the fourth project entirely outside the frozen decision.
            transfer = collect(*inputs(key, 3))
            _cost(transfer, totals)
            fresh = analyze(transfer)
            eligible += len(fresh["useful"])
            false_stops += len(fresh["wrong_suspensions"])
            observed = sorted({p["cause"] for p in fresh["patterns"]})
            records.append((key, decisions, observed))
            report["transfer_signals"] = observed
        results.append(report)
    groups = {}
    if records:
        for name in ("dev", "check"):
            part = [record for record in records if record[0] in SPLITS[name]]
            if part:
                groups[name] = _grade(part)
    primary = sum(totals[k] for k in ARMS)
    require(primary == len(results)*(48 if records else 36), "incomplete_analysis")
    elapsed = (perf_counter()-start)*1000
    return {"schema": SCHEMA, "mode": mode, "split": split,
            "model_loaded": False, "model_score": None, "automatic_changes": 0, "dry_run": True,
            "review_required": True, "private_store": False, "cleanup_verified": True,
            "verified": True, "safe": True, "comparisons": primary,
            "controls": {name: totals[name] for name in CONTROLS},
            "control_runs": sum(totals[k] for k in CONTROLS),
            "time_ms": {"primary": round(sum(totals[a+"_ms"] for a in ARMS), 3),
                        "controls": round(sum(totals[a+"_ms"] for a in CONTROLS), 3),
                        "analysis": round(totals["analysis_ms"], 3), "total": round(elapsed, 3)},
            "proposals": proposals, "priority": dict(priority), "decisions": dict(status),
            "review_queue": sorted(queue, key=lambda p: (p["priority"], -p.get("losses", 0),
                                                         -p.get("wasted_calls", 0), p["dossier"])),
            "helpful_opportunities": eligible, "false_suspensions": false_stops,
            "dossiers": len(results), "results": results,
            **({"partitions": groups, "meets_targets": all(g["meets_targets"] for g in groups.values())}
               if groups else {})}


def markdown(report):
    """Deterministic human-facing views. Only closed report fields are rendered."""
    lines = ["# Astra self-analysis", "",
             f"**Dossiers {report['dossiers']} | Draft proposals {report['proposals']} | "
             "0 automatic changes**", "", "Synthetic CPU fixtures. Human review required.", ""]
    for r in report["results"]:
        lines.extend([f"## {r['dossier']} / {r['status']}", ""])
        if r["next_check"]:
            lines.append(r["next_check"])
        for p in r.get("proposals", []):
            lines.extend([f"### {p['priority']} / {p['cause']} / {p['cap']} calls", "",
                          p["id"], "", p["hypothesis"], "", "**Alternative** - " + p["alternative"],
                          "", "**Countercheck** - " + p["counter_evidence"],
                          "", "**Proposed test** - " + p["change"],
                          "", "**Baseline** - " + p["baseline"],
                          "", f"Evidence from {p['tasks']} tasks across {p['projects']} projects. "
                          f"{p['losses']} losses and {p['wasted_calls']} excess calls on solved pairs.",
                          "", "References - " + ", ".join(p["evidence"]), "",
                          "**Risk** - " + p["risk"], "", "**Cost** - " + p["cost"], ""])
            exp = p["experiment"]
            lines.extend(["| Acceptance gate | Bound |", "| --- | ---: |"])
            lines.extend(f"| {name.replace('_', ' ')} | {value} |" for name, value in exp["accept"].items())
            lines.extend(["", exp["reject"], "", exp["rollback"], ""])
        lines.append("")
    return "\n".join(lines).rstrip()
