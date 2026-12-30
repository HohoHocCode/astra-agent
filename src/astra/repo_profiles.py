"""Replay the registered evidence budgets using a completed, hashed micro sample."""
from __future__ import annotations

import json

from .context_builder import BUDGETS, build
from .protocol import parse_object, require
from .relevance import Hit, Search
from .repo_evidence import packet
from .repo_provider import Observation, source_path
from .repo_tasks import tasks
from .retrieval_router import ARMS, Ranking


class FixedRanking:
    """Recover exactly the first five paths and their signals. Never request more paths."""
    def __init__(self, project, graph, query, arm, original):
        self.index, self.graph, self.query = project.index, graph, query
        data = parse_object(original)
        require(data["question"] == query and data["source"] == project.identity()
                and data["requested"] == arm, "sample_mismatch")
        paths = data["ranked"]
        rows = data["context"]["evidence"]
        require(type(paths) is list and len(paths) == len(rows) <= 5 and
                len(set(paths)) == len(paths) and set(paths) == {r["path"] for r in rows},
                "missing_rank_signals")
        signals = {r["path"]: tuple(r["reasons"]) for r in rows}
        hits = tuple(Hit(source_path(self.index, p), 0, signals[p]) for p in paths)
        observed = Observation(self.index.digest, query, (), data["reason"]) if data["fallback"] else None
        self.ranking = Ranking(arm, data["used"], hits, data["reason"], observed)

    def select(self, arm):
        require(self.ranking.requested == arm, "sample_mismatch")
        return self.ranking

    def context(self, arm, profile):
        return build(self.index, self.query, self.select(arm).hits, profile)


def replay(project, split, samples):
    """All transferred lines must first reconstruct their original packet byte for byte."""
    require(split in ("dev", "check"), "unknown_split")
    project.check()
    graph = Search(project.index).graph
    registered = [q for q in tasks(project.name) if q.split == split]
    questions = [q for q in registered if not any(p in project.excluded for p, _, _ in q.anchors)]
    arms = ARMS if len(samples) == len(questions) * len(ARMS) else ARMS[:2]
    require(set(samples) == {a + "." + q.key for a in arms for q in questions}, "unpaired_trials")
    summary = {}
    for arm in arms:
        totals = {p: dict(credited=0, complete_within_limit=0, oversized=0,
                          fallback=0, packet_bytes=0, evidence_bytes=0) for p in BUDGETS}
        for q in questions:
            text = samples[arm + "." + q.key]
            ranking = FixedRanking(project, graph, q.query, arm, text)
            for profile, row in totals.items():
                report = packet(project, ranking, arm, profile)
                rendered = json.dumps(report, ensure_ascii=False, separators=(",", ":")) + "\n"
                if profile == "micro":
                    require(rendered == text, "sample_mismatch")
                size = len(rendered.encode())
                row["packet_bytes"] += size
                row["evidence_bytes"] += report["context"]["bytes"]
                row["oversized"] += size > 12 * 1024
                row["fallback"] += report["fallback"]
                spans = [(r["path"], s["start"], s["end"]) for r in report["context"]["evidence"]
                         for s in r["snippets"]]
                complete = all(any(p == path and a <= n <= b for path, a, b in spans)
                               for p, n, _ in q.anchors)
                if complete and not report["fallback"]:
                    row["credited"] += 1
                    row["complete_within_limit"] += size <= 12 * 1024
        summary[arm] = totals
    return dict(project=project.name, split=split, scorable=len(questions),
                unavailable=[q.key for q in registered if q not in questions],
                provider_calls=0, model_requests=0, results=summary)
