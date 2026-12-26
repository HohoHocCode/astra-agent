"""Score complete path + symbol spans independently of the retrieval index."""
import ast
from statistics import mean
from time import perf_counter

from .context_builder import BUDGETS, build, byte_count
from .protocol import require
from .relevance import DEFAULT, METHODS, Search
from .repository_index import RepositoryIndex
from .retrieval_fixture import CHECK, DEV, QUERIES, SIZES, snapshot
from .retrieval_labels import EXPECTED


def mandatory(files, key):
    result = []
    for item in EXPECTED[key].split():
        module, symbol = item.split(":")
        path = ("" if module.startswith("tests.") else "src/") + module.replace(".", "/") + ".py"
        node = ast.parse(files[path])
        for name in symbol.split("."):
            node, = [n for n in node.body if getattr(n, "name", None) == name]
        result.append((path, node.lineno, node.end_lineno))
    return result


def score(top, evidence, targets):
    if not targets:
        return {"abstained": not top and not evidence}
    expected = {path for path, _, _ in targets}
    found = len(set(top) & expected)
    rr = next((1/i for i, p in enumerate(top, 1) if p in expected), 0)
    kept = sum(any(row["path"] == path and s["start"] <= a and s["end"] >= b
                   for row in evidence for s in row["snippets"])
               for path, a, b in targets)
    return {"recall5": found/len(expected), "precision5": found/5, "mrr": rr,
            "coverage": kept/len(targets)}


def validate(index, ctx):
    evidence = ctx["evidence"]
    require(byte_count(evidence) == ctx["bytes"] <= BUDGETS[ctx["profile"]], "budget_mismatch")
    for row in evidence:
        last = 0
        for snippet in row["snippets"]:
            a, b = snippet["start"], snippet["end"]
            require(last < a <= b and snippet["text"] == index.lines(row["path"], a, b),
                    "invalid_excerpt")
            last = b


def summarize(rows):
    positive = [r for r in rows if "mrr" in r]
    medium_large = [r for r in positive if r["size"] != "small"]
    unknown = [r for r in rows if "abstained" in r]
    return {**{metric: round(mean(r[metric] for r in positive), 5)
               for metric in ("recall5", "precision5", "mrr", "coverage", "bytes")},
            "reduction": round(mean(r["reduction"] for r in medium_large), 5),
            "abstentions": sum(r["abstained"] for r in unknown), "unanswerable": len(unknown),
            "positives": len(positive)}


def evaluate(split="all", *, details=False):
    require(split in ("dev", "check", "all"), "unknown_split")
    keys = DEV if split == "dev" else CHECK if split == "check" else DEV + CHECK
    timings, results, snapshots = {}, [], {}
    for size in SIZES:
        files = snapshot(size)
        start = perf_counter()
        engine = Search(RepositoryIndex(files))
        timings[size] = {"index_ms": round((perf_counter() - start)*1000, 3)}
        snapshots[size] = engine.index.digest
        for key in keys:
            scale, query = QUERIES[key]
            if scale != size:
                continue
            gold = mandatory(files, key)
            for method in METHODS:
                start = perf_counter()
                hits = engine.rank(query, method)
                elapsed = round((perf_counter() - start)*1000, 3)
                require(hits == engine.rank(query, method), "unstable_ranking")
                top = [h.path for h in hits[:5]]
                for profile in BUDGETS:
                    ctx = build(engine.index, query, hits, profile)
                    validate(engine.index, ctx)
                    require(ctx == build(engine.index, query, hits, profile), "unstable_context")
                    results.append({"task": key, "size": size, "method": method, "profile": profile,
                                    "top": top, "bytes": ctx["bytes"], "rank_ms": elapsed,
                                    "reduction": 1 - ctx["bytes"]/engine.index.size,
                                    **score(top, ctx["evidence"], gold)})
        engine.index.assert_same(files)
        del engine
    summaries = {}
    for group, ids in (("dev", DEV), ("check", CHECK), ("all", DEV + CHECK)):
        if not set(ids) <= set(keys):
            continue
        summaries[group] = {m: {p: summarize([r for r in results if r["task"] in ids and
                                            r["profile"] == p and r["method"] == m])
                                for p in BUDGETS} for m in METHODS}
    for method in METHODS:
        timings[method] = {"mean_rank_ms": round(mean(r["rank_ms"] for r in results
                                                      if r["method"] == method), 3)}
    chosen = summaries[split][DEFAULT]["compact"]
    meets = (chosen["recall5"] >= .85 and chosen["mrr"] >= .75 and chosen["coverage"] >= .80
             and chosen["reduction"] >= .70 and chosen["abstentions"] == chosen["unanswerable"])
    return {"mode": "retrieval", "model_loaded": False, "model_score": None, "tasks": len(keys),
            "selected": DEFAULT, "meets_targets": meets,
            "comparisons": len(results), "verified": True, "snapshots": snapshots, "timings": timings,
            "summary": summaries, **({"rows": results} if details else {})}
