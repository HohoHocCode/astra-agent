"""Compare policies on identical immutable snapshots. Labels enter only after execution."""
from statistics import mean
from time import perf_counter

from .plan_schema import CONTEXT, MAX_CALLS, MAX_REVISIONS, MAX_STEPS, TOOL_BYTES
from .planning_engine import MODES, execute, selected
from .planning_fixture import CHECK, DEV, TASKS, inputs
from .planning_labels import grade, summarize
from .protocol import require
from .relevance import Search
from .repository_index import RepositoryIndex, module_name

CAPS = (4, MAX_CALLS)


def audit(report, engine, cap):
    require(report["calls"] <= cap and report["peak_request_bytes"] <= CONTEXT and
            report["evidence_bytes"] <= TOOL_BYTES and report["revisions"] <= MAX_REVISIONS and
            len(report.get("steps", [])) + report["discarded"] <= MAX_STEPS and
            not report["files_written"] and not report["model_loaded"], "planning_bounds")
    require(report["verified"] == (report["status"] == "completed"), "invalid_completion")
    require(all(row["status"] in ("ok", "output_limit") for row in report["observations"]),
            "unexpected_access")
    # Recheck path, symbol, snapshot and inclusive definition boundaries for each citation.
    for e in report["evidence"]:
        require(e["snapshot"] == engine.index.digest and e["path"] in engine.index.symbols and
                module_name(e["path"]) == e["ref"].split(":")[0] and
                any((s.name, s.start, s.end) == (e["ref"].split(":")[1], e["start"], e["end"])
                    for s in engine.index.symbols[e["path"]]), "invalid_citation")


def evaluate(split="all", *, details=False):
    require(split in ("dev", "check", "all"), "unknown_split")
    keys = {"dev": DEV, "check": CHECK, "all": DEV + CHECK}[split]
    rows = []
    for name in dict.fromkeys(TASKS[k][0] for k in keys):
        files = inputs(name)
        engine = Search(RepositoryIndex(files))
        for key in keys:
            size, query = TASKS[key]
            if name != size:
                continue
            for cap in CAPS:
                for mode in MODES:
                    start = perf_counter()
                    report = execute(engine, query, mode, cap)
                    ms = round((perf_counter() - start)*1000, 3)
                    audit(report, engine, cap)
                    require(report == execute(engine, query, mode, cap), "unstable_plan")
                    engine.index.assert_same(files)
                    rows.append({**grade(key, report), "cap": cap, "policy": mode, "ms": ms,
                                 "citations": len(report["evidence"]),
                                 "unused_citations": sum(e["ref"] not in report["chain"]
                                                         for e in report["evidence"])})
        del engine
    summaries = {}
    for group, subset in (("dev", DEV), ("check", CHECK), ("all", DEV+CHECK)):
        if not set(subset) <= set(keys):
            continue
        summary = summaries[group] = {}
        for cap in CAPS:
            block = summary[str(cap)] = {}
            for mode in MODES:
                parts = [r for r in rows if r["task"] in subset and r["cap"] == cap
                         and r["policy"] == mode]
                metrics = summarize(parts)
                block[mode] = {**metrics, "citations": sum(p["citations"] for p in parts),
                               "unused_citations": sum(p["unused_citations"] for p in parts),
                               "mean_ms": round(mean(p["ms"] for p in parts), 3)}
    primary = summaries[split][str(MAX_CALLS)][selected(MAX_CALLS)]
    meets = (primary["success_rate"] >= .85 and primary["coverage"] >= .90 and
             primary["recovery_rate"] >= .75 and primary["negative_passes"] ==
             primary["tasks"] - primary["solvable"] and not any(r["false_completion"] for r in rows))
    return {"mode": "planning-evaluation", "tasks": len(keys), "comparisons": len(rows),
            "selected": {str(k): selected(k) for k in CAPS}, "meets_targets": meets,
            "model_score": None, "model_loaded": False, "verified": True, "runs_per_cell": 2,
            "summary": summaries, **({"rows": rows} if details else {})}
