"""Four deterministic rankings over the same snapshot. No task IDs or grader data."""
from collections import Counter
from dataclasses import dataclass
from math import log

from .dependency_graph import Graph
from .task_analyzer import analyze, tokens
from .protocol import require

METHODS = ("keyword", "bm25", "graph", "hybrid")
DEFAULT = "graph"  # Selected on R01–R12 before scoring the fixed check split.
WEIGHTS = {"symbol": .30, "graph": .25, "text": .20, "path": .15, "test": .10}


def normalize(scores):
    peak = max(scores.values(), default=0) or 1
    return {path: score / peak for path, score in scores.items()}


@dataclass(frozen=True)
class Hit:
    path: str
    score: float
    reasons: tuple[str, ...]


class Search:
    def __init__(self, index):
        self.index, self.graph = index, Graph(index)
        self.paths = tuple(sorted(index.symbols))
        self.docs = {p: Counter(tokens(index.files[p])) for p in self.paths}
        self.lengths = {p: self.docs[p].total() for p in self.paths}
        self.average = sum(self.lengths.values()) / len(self.paths) or 1
        self.names = {p: set(tokens(p[:-3])) - {"src"} for p in self.paths}
        self.identifiers = {p: [frozenset(tokens(s.name)) for s in index.symbols[p]]
                            for p in self.paths}
        df = Counter(word for doc in self.docs.values() for word in doc)
        self.idf = {w: log(1 + (len(self.paths) - n + .5) / (n + .5)) for w, n in df.items()}

    def _bm25(self, path, terms):
        k = 1.2 * (.25 + .75 * self.lengths[path] / self.average)
        doc = self.docs[path]
        return sum(self.idf.get(word, 0) * doc[word] * 2.2 / (doc[word] + k)
                   for word in sorted(terms))

    def rank(self, query, method=DEFAULT):
        require(method in METHODS, "unknown_method")
        terms = analyze(query)
        reasons = {}
        if method == "keyword":
            scores = {p: len(terms.intersection(self.docs[p])) for p in self.paths}
        elif method == "bm25":
            scores = {p: self._bm25(p, terms) for p in self.paths}
        else:
            scores, reasons = self._structural(terms, method)
        return [Hit(p, round(scores[p], 8), reasons.get(p, (method,)))
                for p in sorted(scores, key=lambda p: (-round(scores[p], 8), p)) if scores[p] > 0]

    def _structural(self, terms, method):
        symbol, path = {}, {}
        for p in self.paths:
            # A precise match to one definition outranks a pile of repeated substrings.
            symbol[p] = max((len(s & terms) ** 2 / max(len(s), 1)
                             for s in self.identifiers[p]), default=0)
            path[p] = len(self.names[p] & terms)
        symbol, path = normalize(symbol), normalize(path)
        text = normalize({p: self._bm25(p, terms) for p in self.paths}) if method == "hybrid" else {}
        seeds = {p: .5 * symbol[p] + .3 * path[p] + .2 * text.get(p, 0) for p in self.paths}
        edges, tests = {}, {}
        wants_tests = bool({"test", "regression"} & terms)
        for p in self.paths:
            adjacent = self.graph.forward[p] | self.graph.reverse[p]
            neighbors = sorted((seeds[q] for q in adjacent), reverse=True)
            edges[p] = sum(neighbors[:3]) / (1 + .2 * len(neighbors))
            tests[p] = 0
            if self.index.kinds[p] == "test":
                tests[p] = (max(neighbors, default=0) + seeds[p]) * (1 if wants_tests else .1)
            elif wants_tests:
                tests[p] = max((seeds[q] for q in adjacent if self.index.kinds[q] == "test"),
                               default=0)
        features = {"symbol": symbol, "graph": normalize(edges), "text": text,
                    "path": path, "test": tests}
        scores, reasons = {}, {}
        for p in self.paths:
            parts = {k: w * features[k].get(p, 0) for k, w in WEIGHTS.items()}
            scores[p] = sum(parts.values())
            reasons[p] = tuple(f"{k}={v:.4f}" for k, v in parts.items() if v)
        return scores, reasons
