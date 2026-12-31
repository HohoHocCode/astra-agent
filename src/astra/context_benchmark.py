"""Paired CPU study. Candidates receive a snapshot, query and fixed ranking only."""
from __future__ import annotations

from hashlib import sha256
import json
from statistics import median
from time import perf_counter_ns

from .context_builder_v2 import DEFAULT_OPTION, brief
from .context_cases import PUBLIC, dataset
from .context_diagnostics import PROMPT_LIMIT, baseline_trace, grade, oracle, summarize
from .context_scoring import POLICIES
from .protocol import require
from .repo_evidence import packet
from .retrieval_router import Router

RANKERS = ("bm25", "graph")
ALL = ("C0", *POLICIES)
# Chosen on the 16 public Dev questions at 2d2abe9, before confirmation.
FROZEN = "no-intent"


def paired(rows, control):
    require(len(rows) == len(control) and [r["key"] for r in rows] ==
            [r["key"] for r in control], "unpaired_trials")
    base = {r["key"] for r in control if r["complete"]}
    got = {r["key"] for r in rows if r["complete"]}
    summary = summarize(rows)
    return dict(**summary, gains=sorted(got - base), losses=sorted(base - got))


def decision(table, split):
    """Policy for the primary BM25 table. A recommendation never changes the default."""
    require(split in ("dev", "check"), "unknown_split")
    base = table["C0"]
    expected = 16 if split == "dev" else 24
    require(all(v["n"] == expected for v in table.values()), "incomplete_study")
    ordered, credit = [], {}
    for name, result in table.items():
        if name == "C0":
            continue
        measured = bool(base["bpe"] and result["bpe"])
        cost = measured and result["bpe"] * 10 <= base["bpe"] * 11
        speed = result["p95_ms"] - base["p95_ms"] <= 50
        valid = not result["losses"] and not result["duplicate"] and result["fits"] == expected
        gains = len(result["gains"])
        improvement = valid and gains >= (2 if split == "dev" else 4)
        efficient = (valid and not gains and measured and speed and
                     result["bpe"] * 5 <= base["bpe"] * 4)
        credit[name] = dict(eligible=improvement, bpe_ok=cost, latency_ok=speed,
                            quality_gate=improvement and cost and speed,
                            efficiency_only=efficient, target_65=result["complete"] >= 16
                            if split == "check" else None)
        if improvement and measured:
            ordered.append((not (cost and speed), -result["complete"], -result["matched"],
                            result["bpe"], ALL.index(name), name))
    return dict(measured=all(v["bpe"] is not None for v in table.values()),
                dev_selection=min(ordered)[-1] if ordered and split == "dev" else None,
                gates=credit, adopted=False)


def _wire(project, router, arm, variant, trace=None):
    out = (packet(project, router, arm) if variant == "C0" else
           brief(project, router, arm, variant=variant, trace=trace))
    text = json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n"
    return out, text


def compare_one(project, case, arm, variants, guard, counter=None, samples=None, offset=0):
    require(arm in RANKERS and variants and variants[0] == "C0"
            and len(set(variants)) == len(variants) and set(variants) <= set(ALL),
            "unpaired_trials")
    guard()
    router = Router(project.index, case.query)
    ranking = router.select(arm)
    reference, reports, traces = {}, {}, {}
    clocks = {name: [] for name in variants}
    for name in variants:
        trace = {}
        report, text = _wire(project, router, arm, name, trace)
        reference[name], reports[name] = text, report
        traces[name] = trace if name != "C0" else baseline_trace(
            project.index, case.query, ranking.hits, report["context"])
    for rep in range(3):
        shift = (offset + rep) % len(variants)
        for name in variants[shift:] + variants[:shift]:
            guard()
            start = perf_counter_ns()
            _, text = _wire(project, router, arm, name)
            elapsed = perf_counter_ns() - start
            require(text == reference[name], "unstable_packet")
            clocks[name].append(elapsed)
    # Only after every timed method has completed does the scorer consult the anchors.
    bounds = oracle(project, case, router, ranking)
    output = {}
    for name in variants:
        guard()
        text = reference[name]
        row = grade(project, case, ranking, reports[name], traces[name], bounds)
        require(row["packet_bytes"] == len(text.encode()), "byte_mismatch")
        if name != "C0":
            require(row["packet_bytes"] <= PROMPT_LIMIT, "handoff_limit")
        if samples is not None:
            samples[arm + "." + name + "." + case.key] = text
        output[name] = dict(row, median_ms=round(median(clocks[name]) / 1e6, 4),
                            elapsed_ns=clocks[name], sha256=sha256(text.encode()).hexdigest(),
                            bpe=counter(text) if counter else None)
    return output


def study(split, guard, *, counter=None, save=None, detail=False, controls=False):
    require(split in ("dev", "check", "synthetic"), "unknown_split")
    if split == "check":
        require(FROZEN == DEFAULT_OPTION and FROZEN in POLICIES and not controls
                and counter is not None,
                "confirmation_locked")
        variants = ("C0", FROZEN)
    else:
        variants = ("C0",) if controls else ALL
    names = PUBLIC if split != "synthetic" else ("synthetic",)
    corpus = []
    for name in names:
        project, cases = dataset(name, "check" if split == "check" else "dev")
        corpus.extend((project, case) for case in cases)
    require(len(corpus) == (16 if split == "dev" else 24), "incomplete_study")
    results = dict(split=split, versions=variants, timing_passes=3, model_requests=0,
                   provider_calls=0, rankings={}, samples=[])
    data = {arm: {v: [] for v in variants} for arm in RANKERS}
    saved = {}
    for i, (project, case) in enumerate(corpus):
        for arm in RANKERS:
            rows = compare_one(project, case, arm, variants, guard, counter,
                               saved if save else None, i)
            for v in variants:
                data[arm][v].append(rows[v])
            if save and len(saved) >= 40:
                results["samples"].append(save(saved))
                saved = {}
    if save and saved:
        results["samples"].append(save(saved))
    for arm, group in data.items():
        table = {v: paired(rows, group["C0"]) for v, rows in group.items()}
        results["rankings"][arm] = table
    if detail:
        results["details"] = data
    if split != "synthetic" and not controls:
        results["decision"] = decision(results["rankings"]["bm25"], split)
    guard()
    return results
