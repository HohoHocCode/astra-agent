"""CPU comparison. The old recovery and transfer corpora are never opened here."""
from __future__ import annotations

import collections
import tempfile
import time
from pathlib import Path

from .protocol import require
from .route_cases import SHAPES, fixture
from .route_memory import MEMORIES, Experience, replay
from .route_search import POLICIES, Topology, search

BUDGETS = (4, 6, 12)
REVISIONS = ("base", "rename", "refresh", "drift")


def counters():
    return collections.Counter(dict(tasks=0, success=0, helpful=0, harmful=0, misses=0,
                                    reads=0, duplicate_reads=0, replans=0, pruned=0,
                                    early=0, unsupported=0, stale=0, ns=0))


def account(result, oracle, ref, row):
    grade = oracle.score(result.response, result.reads)
    baseline = oracle.score(ref.response, ref.reads)["ok"]
    ok = grade["ok"]
    row.update(tasks=1, success=int(ok), helpful=int(ok and not baseline),
               harmful=int(baseline and not ok), misses=len(result.misses),
               reads=len(result.reads), duplicate_reads=len(result.reads) - len(result.unique),
               replans=result.replans, pruned=result.pruned, early=int(result.stopped),
               unsupported=int(grade["answer_correct"] and not grade["supported"]),
               stale=int(bool(result.response) and not grade["answer_correct"]))
    require(row["unsupported"] == row["stale"] == 0, "invalid_certificate")


def planning(split, *, count=64):
    require(count in (8, 64), "study_size")
    table = {}
    for cap in BUDGETS:
        scores = {name: counters() for name in POLICIES}
        for n in range(count):
            problem, oracle = fixture(split, n, budget=cap)
            # Parse once per snapshot. Exclude this shared cost from all timing columns.
            graph = Topology(problem)
            baseline = search(problem, "root", topology=graph)
            for k in range(len(POLICIES)):
                policy = POLICIES[(n + k) % len(POLICIES)]
                start = time.perf_counter_ns()
                trial = search(problem, policy, topology=graph)
                scores[policy]["ns"] += time.perf_counter_ns() - start
                require(len(trial.reads) <= cap, "overspend")
                account(trial, oracle, baseline, scores[policy])
                if not oracle.score(trial.response, trial.reads)["ok"]:
                    label = "miss_" + SHAPES[n % len(SHAPES)][0]
                    scores[policy][label] += 1
        table[str(cap)] = scores
    return table


def memory(split, *, count=64):
    require(count in (8, 64), "study_size")
    table = {mode: {r: counters() for r in REVISIONS} for mode in MEMORIES}
    seeds = counters()
    # One learning episode per independent origin. No label, history or cache sharing.
    for n in range(count):
        base, oracle = fixture(split, n, budget=12)
        graph = Topology(base)
        seed = search(base, "prefix", topology=graph)
        account(seed, oracle, seed, seeds)
        rows = {r: fixture(split, n, revision=r, budget=4) for r in REVISIONS}
        controls = {r: search(p, "prefix") for r, (p, _) in rows.items()}
        for mode in MEMORIES:
            with tempfile.TemporaryDirectory(prefix="astra-routes-") as raw:
                store = Experience(mode, Path(raw))
                store.save(graph, base, seed)
                for revision, (problem, label) in rows.items():
                    hits, reads, old_ns = store.hits, store.lookups, store.elapsed_ns
                    start = time.perf_counter_ns()
                    result = replay(problem, store)
                    score = table[mode][revision]
                    score.update(ns=time.perf_counter_ns() - start, hits=store.hits - hits,
                                 lookups=store.lookups - reads, store_ns=store.elapsed_ns - old_ns)
                    if revision == "base":
                        score.update(writes=store.writes, write_ns=old_ns)
                    require(len(result.reads) <= 4, "overspend")
                    account(result, label, controls[revision], score)
            require(not Path(raw).exists(), "cleanup_failed")
    # The persistence adapter cannot influence the chosen sequence.
    for key in REVISIONS:
        a, b = table["ram"][key], table["sqlite"][key]
        require(all(a[k] == b[k] for k in set(a) | set(b) if not k.endswith("ns")),
                "persistence_mismatch")
    return dict(training=seeds, policies=table)
