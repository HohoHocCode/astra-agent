"""Matched Adaptive investigations. Oracles only inspect completed reports."""
from math import ceil
from pathlib import Path
from statistics import median
import tempfile
from time import perf_counter

from .experience_fixture import CHECK, DEV, category, sample
from .experience_labels import grade
from .memory_planner import experience_run
from .memory_schema import MAX_HINT_BYTES, MAX_HINTS
from .memory_store import connect, database
from .planning_eval import audit
from .protocol import require
from .relevance import Search
from .repository_index import RepositoryIndex


METHODS = ("off", "stateless", "route", "general", "hybrid")
BASES = ("off", "stateless", "general")
CAPS = (4, 12)
SPLITS = {"dev": DEV, "check": CHECK, "all": DEV + CHECK}


def probe(root, key, policy, cap, *, learn=False, prior=False, fault=False, session=None):
    require(policy in METHODS and cap in CAPS, "invalid_experiment")
    project, files, query = sample(key, prior=prior)
    mode = "off" if policy == "off" else ("learn" if learn else "read")
    start = perf_counter()
    engine = Search(RepositoryIndex(files))
    r = experience_run(engine, query, project, root=root, mode=mode, cap=cap,
                       policy="general" if policy == "off" else policy, session=session)
    elapsed = round((perf_counter()-start)*1000, 4)
    audit(r, engine, cap)
    engine.index.assert_same(files)
    m = r["memory"]
    # Production falls back on storage faults. A measurement must fail
    # instead of silently benchmarking the fallback as a memory policy.
    require(m["state"] not in ("UNAVAILABLE", "WRITE_SKIPPED"), "storage_measurement_failed")
    if learn and (policy == "general" or m.get("memory_checked")):
        require(m["stored"], "learning_measurement_failed")
    require(m["retrieved"] <= MAX_HINTS and m["hint_bytes"] <= MAX_HINT_BYTES
            and (learn or not m["stored"]), "unexpected_memory_effect")
    # Prior snapshots are setup only. A recovery which hit a budget is an
    # observed learning attempt, not a positive example to replace or drop.
    score = grade(key, r, fault=fault) if not prior else {}
    lookups = int(m.get("memory_checked", policy == "general"))
    if policy == "hybrid" and category(key) in ("simple", "large"):
        require(not lookups and not m["stored"], "unnecessary_memory_access")
    return {"id": key, "policy": policy, "cap": cap, "status": r["status"], **score,
            "calls": r["calls"], "revisions": r["revisions"], "ms": elapsed,
            "read_ms": m["read_ms"] if lookups else 0, "write_ms": m["write_ms"],
            "stored": m["stored"], "lookups": lookups,
            "model_loaded": r["model_loaded"], "size_applied": m.get("size_applied", False),
            "reason": m.get("reason"), "state": m["state"], "peak_bytes": r["peak_request_bytes"]}


def prepare(root, key):
    kind = category(key)
    r = probe(root, key, "general", 12, learn=True, prior=kind == "stale")
    require(r["stored"], "seed_not_recorded")
    if kind == "conflict":
        with connect(root, write=True) as db:
            count = db.execute("""UPDATE strategies SET state='DISPUTED'
                WHERE action='prefer_candidate' AND state='ACTIVE'""").rowcount
            require(count == 1, "missing_conflict")
    return r


def totals(rows):
    return {"cases": len(rows), **{k: sum(r[k] for r in rows) for k in
            ("correct", "calls", "revisions", "candidate_reordered", "lookups",
             "false_completion", "invalid_uses")}}


def loss(rows):
    base = {(r["id"], r["phase"], r["cap"], r["policy"]): r["correct"] for r in rows}
    return {policy: sum(not r["correct"] and base[r["id"], r["phase"], r["cap"], policy]
                        for r in rows if r["policy"] == "hybrid") for policy in BASES}


def route_result(rows, keys):
    selected = [r for r in rows if r["id"] in keys and r["phase"] == "warm" and r["cap"] == 12
                and category(r["id"]) in ("ambiguous", "recovery")]
    groups = {p: totals([r for r in selected if r["policy"] == p]) for p in METHODS}
    s, h = groups["stateless"], groups["hybrid"]
    def saving(k):
        return round(1-h[k]/s[k], 5) if s[k] else None
    calls, revisions = saving("calls"), saving("revisions")
    return {"methods": groups, "call_reduction": calls, "revision_reduction": revisions,
            "meets_targets": (calls or 0) >= .10 and (revisions or 0) >= .30
            and h["correct"] == s["correct"] == s["cases"]}


def evaluate(split="all", *, details=False):
    require(split in SPLITS, "unknown_split")
    keys = SPLITS[split]
    rows, seed_stops = [], []
    for key in keys:
        with tempfile.TemporaryDirectory(prefix="astra-exp-") as tmp:
            warm, cold = Path(tmp)/"warm", Path(tmp)/"cold"
            warm.mkdir()
            seed = prepare(warm, key)
            if seed["status"] != "completed":
                seed_stops.append(key)
            source = database(warm)
            original = source.read_bytes()
            for phase, root in (("cold", cold), ("warm", warm)):
                for cap in CAPS:
                    for policy in METHODS:
                        fault = phase == "warm" and category(key) in ("conflict", "stale")
                        row = probe(root, key, policy, cap, fault=fault)
                        rows.append({"phase": phase, **row})
                        require(phase == "warm" or not row["candidate_reordered"], "cold_leak")
            require(not cold.exists() and source.read_bytes() == original, "probe_mutation")
    summary = {}
    for phase in ("cold", "warm"):
        summary[phase] = {}
        for cap in CAPS:
            sub = [r for r in rows if r["phase"] == phase and r["cap"] == cap]
            summary[phase][str(cap)] = {p: totals([r for r in sub if r["policy"] == p])
                                       for p in METHODS}
    routes = {s: route_result(rows, SPLITS[s]) for s in ("dev", "check") if split in (s, "all")}
    regressions = loss(rows)
    unwanted = sum(r["lookups"] for r in rows if r["policy"] == "hybrid" and
                   category(r["id"]) in ("large", "simple"))
    safe = (not any(regressions.values()) and not unwanted and
            not any(r["false_completion"] or r["invalid_uses"] for r in rows))
    original = sum(r["registered_false_completion"] for r in rows)
    return {"mode": "experience-evaluation", "split": split, "comparisons": len(rows),
            "registered_false_completions": original, "oracle_revision": "E30-erratum",
            "false_completions": sum(r["false_completion"] for r in rows),
            "invalid_uses": sum(r["invalid_uses"] for r in rows),
            "verified": True, "safe": safe, "model_loaded": False, "model_score": None,
            "meets_targets": safe and all(v["meets_targets"] for v in routes.values()),
            "regressions": regressions, "control_lookups": unwanted, "seed_stops": seed_stops,
            "routes": routes, "summary": summary, **({"rows": rows} if details else {})}


def compare(split="check"):
    """Five matched warm passes at twelve calls. Charge seeding separately."""
    require(split in SPLITS, "unknown_split")
    keys = SPLITS[split]
    samples = {p: [0.0]*len(METHODS) for p in METHODS}
    seeds, first = [], []
    for key in keys:
        with tempfile.TemporaryDirectory(prefix="astra-compare-") as tmp:
            root = Path(tmp)
            seeds.append(prepare(root, key)["ms"])
            same = {}
            for i in range(len(METHODS)):
                for p in METHODS[i:] + METHODS[:i]:
                    r = probe(root, key, p, 12, fault=category(key) in ("stale", "conflict"))
                    signature = tuple(r[k] for k in ("correct", "status", "calls", "revisions",
                                                      "candidate_reordered", "invalid_uses",
                                                      "lookups", "state", "size_applied"))
                    require(same.setdefault(p, signature) == signature, "unstable_result")
                    require(not r["false_completion"] and not r["invalid_uses"], "invalid_experience")
                    samples[p][i] += r["ms"]
                    if not i:
                        first.append({"phase": "warm", **r})
    def timing(v):
        return {"p50_ms": round(median(v), 3), "p95_ms": round(sorted(v)[ceil(len(v)*.95)-1], 3),
                "passes_ms": [round(t, 3) for t in v]}
    regressions = loss(first)
    return {"mode": "experience-comparison", "split": split, "tasks": len(keys),
            "verified": True, "safe": not any(regressions.values()), "regressions": regressions,
            "model_loaded": False, "comparisons": len(keys)*len(METHODS)**2,
            "seed_ms": round(sum(seeds), 3), "methods": {
                p: {**timing(times), **totals([r for r in first if r["policy"] == p])}
                for p, times in samples.items()}}
