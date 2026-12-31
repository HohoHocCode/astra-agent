"""Post-hoc line accounting. No scorer inputs belong in the builder."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import math

from .context_builder import _merge, _spans, byte_count
from .protocol import require
from .repo_evidence import packet, verify
from .task_analyzer import analyze

PROMPT_LIMIT = 12 * 1024


@dataclass(frozen=True)
class Given:
    """Expose a fixed ranking to the old packet writer. No evidence is synthesized."""
    router: object
    ranking: object
    value: dict

    @property
    def index(self):
        return self.router.index

    @property
    def query(self):
        return self.router.query

    @property
    def graph(self):
        return self.router.graph

    def select(self, arm):
        require(arm == self.ranking.requested, "sample_mismatch")
        return self.ranking

    def context(self, arm, profile):
        require(arm == self.ranking.requested and profile == self.value["profile"],
                "sample_mismatch")
        return self.value


def positions(evidence):
    return [(item["path"], i) for item in evidence for span in item["snippets"]
            for i in range(span["start"], span["end"] + 1)]


def oracle(project, case, router, ranking):
    """A real fitting witness is sufficient. A rejected witness is not an impossibility proof."""
    required = case.required
    eligible = {p for p, _ in required} <= {h.path for h in ranking.hits[:5]}
    lower = sum(len(project.index.lines(p, n, n).encode()) for p, n in required)
    if not eligible or lower > 8192:
        return dict(eligible=eligible, witness=False, lower_bytes=lower)
    entries = []
    for hit in ranking.hits[:5]:
        spans = [(n, n) for p, n in required if p == hit.path]
        if spans:
            entries.append(_merge(project.index, hit.path, spans, hit.reasons))
    size = byte_count(entries)
    fits = False
    if size <= 8192:
        ctx = dict(profile="micro", limit=8192, bytes=size, evidence=entries,
                   omitted=[], status="partial")
        report = packet(project, Given(router, ranking, ctx), ranking.requested)
        fits = byte_count(report) + 1 <= PROMPT_LIMIT
    return dict(eligible=True, witness=fits, lower_bytes=lower)


def baseline_trace(index, query, hits, context):
    """Explain existing candidate and budget decisions without modifying v1."""
    terms = analyze(query)
    paths = [h.path for h in hits[:5]]
    offered, budget = set(), set()
    dropped = {(o["path"], o["start"], o["end"]) for o in context["omitted"]}
    for p in paths:
        for ranges in _spans(index, p, terms):
            for a, b in ranges + list(index.imports[p]):
                for n in range(a, b + 1):
                    offered.add((p, n))
                    if (p, *ranges[0]) in dropped:
                        budget.add((p, n))
    return dict(offered=offered, budget=budget, ranked=set(paths))


def classify(case, seen, trace, fits):
    """F1–4/7 are direct explanations. F5 and F6 are co-occurring symptoms."""
    codes = Counter()
    for key in case.required - seen:
        code = ("F1" if key[0] not in trace["ranked"] else
                "F2" if key not in trace["offered"] else
                "F4" if key in trace["budget"] else "F3")
        codes[code] += 1
    if not fits:
        codes["F7"] += 1
    if seen & case.required and case.required - seen and case.group in (
            "bug", "caller", "impact", "dependency", "test"):
        codes["F5"] += 1
    return codes


def grade(project, case, ranking, report, trace, bounds):
    """Check every displayed line, including lines outside the registered relevant ranges."""
    project.check()
    ctx = report["context"]
    require(report["source"] == project.identity() and report["question"] == case.query
            and report["requested"] == ranking.requested and report["used"] == ranking.used
            and report["ranked"] == [h.path for h in ranking.hits[:5]], "unpaired_trials")
    verify(project.index, ctx, ranking)
    rows = ctx["evidence"]
    delivered = positions(rows)
    seen = set(delivered)
    texts = [s.strip() for row in rows for span in row["snippets"]
             for s in span["text"].split("\n") if s.strip()]
    repeated = len(texts) - len(set(texts))
    fit = byte_count(report) + 1 <= PROMPT_LIMIT
    matched = len(case.required & seen)
    relevant = sum(any(p == path and a <= n <= b for path, a, b in case.ranges)
                   for p, n in seen)
    codes = classify(case, seen, trace, fit)
    if repeated and matched < len(case.required):
        codes["F6"] += 1
    return dict(key=case.key, group=case.group, **bounds, matched=matched,
                anchors=len(case.required), relevant=relevant, lines=len(delivered),
                repeated=repeated, nonblank=len(texts), duplicate=len(delivered) - len(seen),
                spans=sum(len(row["snippets"]) for row in rows),
                files=len(rows), evidence_bytes=ctx["bytes"], packet_bytes=byte_count(report) + 1,
                fits=fit, complete=fit and bool(rows) and not report["fallback"]
                and matched == len(case.required), failures=dict(sorted(codes.items())))


def percentile(values, q=95):
    require(values and 0 < q <= 100, "no_measurements")
    return sorted(values)[math.ceil(len(values) * q / 100) - 1]


def summarize(rows):
    require(rows and len({r["key"] for r in rows}) == len(rows), "unpaired_trials")
    fields = ("complete", "eligible", "witness", "matched", "anchors", "relevant", "lines",
              "repeated", "nonblank", "duplicate", "spans", "files", "evidence_bytes",
              "packet_bytes", "fits")
    out = {f: sum(r[f] for r in rows) for f in fields}
    failures = Counter()
    for r in rows:
        failures.update(r["failures"])
    latencies = [r["median_ms"] for r in rows]
    tokens = [r.get("bpe") for r in rows]
    return dict(**out, n=len(rows), required_recall=round(out["matched"] / out["anchors"], 4),
                precision_proxy=round(out["relevant"] / max(out["lines"], 1), 4),
                repeated_ratio=round(out["repeated"] / max(out["nonblank"], 1), 4),
                p95_ms=percentile(latencies), p50_ms=percentile(latencies, 50),
                bpe=sum(tokens) if None not in tokens else None,
                failures=dict(sorted(failures.items())))
