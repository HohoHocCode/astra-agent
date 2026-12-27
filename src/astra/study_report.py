"""Pair released live rows by scenario, not by run order. No new model request."""
from __future__ import annotations

from collections import Counter

from .live_metrics import compare, metrics
from .live_study import ARMS, traverse
from .protocol import require
from .route_cases import ENTRY, fixture
from .route_search import Topology, search


def identity(item):
    result = item["result"]
    arm, split, index = (result[k] for k in ("arm", "split", "index"))
    budget, revision = result["budget"], result["revision"]
    require(arm in ARMS and split in ("dev", "check") and type(index) is int and 0 <= index < 64
            and item["case"] == f"{split}-{index:02}-{arm}"
            and budget in (4, 6, 12) and revision in ("base", "refresh", "rename", "drift"),
            "study_identity")
    require(all(type(result[k]) is bool for k in ("ok", "answer_correct", "supported"))
            and result["ok"] == (result["answer_correct"] and result["supported"]),
            "study_score")
    require(bool(item["rows"]) or (arm == "hybrid" and result.get("plans") == 0),
            "missing_model_decision")
    return arm, (split, index, budget, revision)


def label(key):
    split, index, budget, revision = key
    return f"{split}-{index:02}-{budget}-{revision}"


def cpu_reference(keys):
    """This fixed, no-inference comparator sees only indices from the supplied rows."""
    for key in keys:
        split, index, budget, revision = key
        problem, oracle = fixture(split, index, budget=budget, revision=revision)
        route = search(problem, "reserved")
        score = oracle.score(route.response, route.reads)
        yield dict(case=label(key), rows=[],
                   result=dict(**score, reads=len(route.reads), replans=route.replans))


def describe(group):
    results = [r["result"] for r in group]
    counts = {k: sum(r.get(k, 0) for r in results)
              for k in ("reads", "reused", "invalid", "plans", "replans", "hits", "writes",
                        "lookups", "advice_ns", "seed_reads", "answer_correct", "supported")}
    counts["no_inference"] = sum(not r["rows"] for r in group)
    counts["bound"] = sum(r.get("bound", False) for r in results)
    # The first screen predates the diagnostic flags. Never impute missing observations.
    counts["diagnostics"] = {k: dict(yes=sum(r.get(k) is True for r in results),
                                     measured=sum(type(r.get(k)) is bool for r in results))
                             for k in ("syntax", "contains_value", "contains_citation", "extra_text")}
    counts["stops"] = dict(Counter(r["stop"] for r in results if "stop" in r))
    counts["elapsed_s"] = (sum(r["elapsed_s"] for r in results)
                           if all("elapsed_s" in r for r in results) else None)
    return {**metrics(group), **counts}


def fixed_reference(keys, candidates):
    rows = []
    for key in keys:
        split, index, budget, revision = key
        problem, oracle = fixture(split, index, budget=budget, revision=revision)
        graph = Topology(problem)
        answer, reads = traverse(problem, graph, [p for p in graph.paths.values() if p != ENTRY])
        rows.append(dict(case=label(key), rows=[],
                         result=dict(**oracle.score(answer, reads), reads=len(reads))))
    return dict(success=sum(r["result"]["ok"] for r in rows),
                reads=sum(r["result"]["reads"] for r in rows),
                gains=[b["case"] for a, b in zip(rows, candidates, strict=True)
                       if b["result"]["ok"] and not a["result"]["ok"]],
                losses=[b["case"] for a, b in zip(rows, candidates, strict=True)
                        if a["result"]["ok"] and not b["result"]["ok"]])


def paired(cases, control, variants, *, reuse_minimal=False):
    """Require complete paired coverage. Never select the better of two repeats."""
    names = [control, *variants]
    require(variants and len(names) == len(set(names)) and all(n in ARMS for n in names),
            "study_comparison")
    if reuse_minimal:
        require("react" in names and "P01" not in names, "ambiguous_control")
    groups = {k: {} for k in names}
    reused = []
    for item in cases:
        arm, key = identity(item)
        if reuse_minimal and arm == "P01":
            arm = "react"
            reused.append(label(key))
        if arm not in names:
            continue
        require(key not in groups[arm], "duplicate_study_row")
        groups[arm][key] = dict(item, case=label(key))
    keys = sorted(groups[control])
    require(keys and all(sorted(data) == keys for data in groups.values()), "unpaired_trials")
    require(len({k[0] for k in keys}) == 1, "mixed_split")
    ordered = {k: [data[key] for key in keys] for k, data in groups.items()}
    reference = list(cpu_reference(keys))
    other = (dict(fixed_order=fixed_reference(keys, ordered["typed_plan"]))
             if "typed_plan" in names else {})
    return dict(control=control, scenarios=[label(k) for k in keys], reused_p01=sorted(reused),
                **other,
                arms={k: describe(data) for k, data in ordered.items()},
                differences={k: compare(ordered[control], ordered[k]) for k in variants},
                reserved=dict(success=sum(c["result"]["ok"] for c in reference),
                              reads=sum(c["result"]["reads"] for c in reference),
                              helpful=[c["case"] for c, b in zip(reference, ordered[control])
                                       if c["result"]["ok"] and not b["result"]["ok"]],
                              harmful=[c["case"] for c, b in zip(reference, ordered[control])
                                       if b["result"]["ok"] and not c["result"]["ok"]]))
