"""Optional rankings over an immutable Astra index. No shell, disk, network or labels."""
from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass

from .context_builder import BUDGETS, build
from .protocol import require
from .relevance import Hit, Search
from .repo_provider import Observation, question
from .task_analyzer import analyze

ARMS = ("graph", "bm25", "repowise", "fusion", "routed")
RELATIONAL = frozenset("call caller callee depend dependency import impact use test regression "
                       "change affected downstream upstream implement reference invoke".split())


def relational(query):
    # Some relation verbs are stop words in Astra's existing lexical ranker.
    return bool(analyze(query) & RELATIONAL or re.search(
        r"\b(?:trace|through|change|changing|uses|using|calls?|called|used|imports?|"
        r"gọi|ảnh hưởng|phụ thuộc|thay đổi|kiểm thử|sử dụng|liên quan)\b",
        query, re.IGNORECASE))


def fuse(left, right):
    """RRF over unique file rankings, k=60. Stable ties by path."""
    scores = defaultdict(float)
    reasons = defaultdict(list)
    for label, ranking in (("graph", left), ("repowise", right)):
        for rank, item in enumerate(ranking, 1):
            scores[item.path] += 1 / (60 + rank)
            reasons[item.path].append(f"{label}#{rank}")
    return tuple(Hit(path, round(scores[path], 9), tuple(reasons[path]))
                 for path in sorted(scores, key=lambda p: (-scores[p], p)))


def direct(index, query, native):
    if not native or relational(query):
        return False
    words = set(re.findall(r"[A-Za-z_]\w*", query, re.ASCII))
    matches = [p for p, rows in index.symbols.items() for s in rows
               if s.name.split(".")[-1] in words]
    return matches == [native[0].path]


@dataclass(frozen=True)
class Ranking:
    requested: str
    used: str
    hits: tuple[Hit, ...]
    reason: str = ""
    external: Observation | None = None


class Router:
    """Task-scoped cache. Re-create this object on each question or source change."""
    def __init__(self, index, query, provider=None):
        self.query = question(query)
        self.native = Search(index)
        self.index = index
        self.graph = self.native.graph
        self._provider = provider
        self._observation = None
        self._rankings = {}

    def _observe(self):
        if self._observation is None:
            datum = (self._provider.observe(self.query) if self._provider else
                     Observation(self.index.digest, self.query, (), "not_configured"))
            require(isinstance(datum, Observation), "invalid_observation")
            datum.validate(self.index, self.query)
            self._observation = datum
        return self._observation

    def select(self, arm):
        require(arm in ARMS, "unknown_method")
        self.index.assert_same(self.index.files)
        if arm not in self._rankings:
            self._rankings[arm] = self._select(arm)
        return self._rankings[arm]

    def _select(self, arm):
        native = tuple(self.native.rank(self.query, "bm25" if arm == "bm25" else "graph"))
        if arm in ("graph", "bm25"):
            return Ranking(arm, arm, native)
        if arm == "routed" and direct(self.index, self.query, native):
            return Ranking(arm, "graph", native, "direct")
        observed = self._observe()
        if observed.reason or not observed.paths:
            return Ranking(arm, "graph", native, observed.reason or "no_candidates", observed)
        hints = tuple(Hit(p, round(1 / n, 9), (f"repowise#{n}",))
                      for n, p in enumerate(observed.paths, 1))
        if arm == "repowise":
            return Ranking(arm, arm, hints, external=observed)
        return Ranking(arm, "fusion", fuse(native, hints), external=observed)

    def rank(self, query, method):
        """Compatible with ReadTools.rank and ReadTools.context without changing run.py."""
        require(query == self.query, "observation_mismatch")
        return self.select(method).hits

    def context(self, arm, profile="micro"):
        require(profile in BUDGETS, "unknown_budget")
        return build(self.index, self.query, self.select(arm).hits, profile)
