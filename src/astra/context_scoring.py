"""Rank statements within a fixed set of files. No case, project or path-specific weights."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from math import log2

from .protocol import require
from .task_analyzer import tokens


@dataclass(frozen=True)
class Policy:
    packing: str
    intent: bool = True
    relations: bool = False
    diversity: bool = False
    lexical: bool = False


# The keys also define the simplicity order for the last tie break on Dev.
POLICIES = {
    "C1": Policy("P0", intent=False, lexical=True),
    "C2": Policy("P0"),
    "C3-greedy": Policy("P1"),
    "C3-density": Policy("P2"),
    "C3": Policy("P3"),
    "C4": Policy("P3", relations=True, diversity=True),
    "no-intent": Policy("P3", intent=False, relations=True, diversity=True),
    "no-relations": Policy("P3", diversity=True),
    "no-diversity": Policy("P3", relations=True),
    "no-global": Policy("P0", relations=True, diversity=True),
}


@dataclass(frozen=True, slots=True)
class Scored:
    unit: object
    score: int
    reasons: tuple[str, ...]
    coverage: frozenset[str]


def relation_cues(graph, hits, units, intent):
    """One hop. Treat matching identifiers as hints, never proof of a dynamic invocation."""
    paths = {h.path for h in hits[:5]}
    calls = defaultdict(set)
    for path in paths:
        for other, symbol, n in graph.callees[path]:
            if other in paths:
                calls[path, n].add((other, symbol.casefold()))
    marked, destinations = set(), set()
    for u in units:
        leaf = u.owner.rsplit(".", 1)[-1].casefold()
        for line in range(u.start, u.end + 1):
            for dest in calls.get((u.path, line), ()):
                if dest[1] in intent.identifiers or leaf in intent.identifiers or u.literal:
                    marked.add((u.path, u.start))
                    destinations.add(dest)
    return marked, destinations


def _role(u, kinds):
    bonus = 0
    if "definition" in kinds and u.role in ("definition", "class", "assign"):
        bonus += 7
    if kinds & {"caller", "callee", "impact", "dependency"} and u.calls:
        bonus += 6
    if kinds & {"impact", "dependency"} and u.role == "import":
        bonus += 4
    if "bug" in kinds and u.role in ("error", "condition", "return"):
        bonus += 6
    if "explain" in kinds and u.role in ("condition", "return"):
        bonus += 2
    if kinds & {"test", "impact"} and u.role == "assert":
        bonus += 6
    return bonus


def score(units, graph, hits, intent, policy, *, skipped=0):
    require(policy in POLICIES.values(), "unknown_builder")
    freq = Counter(w for u in units for w in u.words)
    population = len(units) + skipped  # All statements count, including zero-overlap rows.
    weight = {word: min(10, 2 + int(log2((1 + population) / (1 + n))))
              for word, n in freq.items()}
    order = {h.path: i for i, h in enumerate(hits[:5])}
    marked, destinations = (relation_cues(graph, hits, units, intent)
                            if policy.relations else (set(), set()))
    kinds = intent.kinds if policy.intent else frozenset()
    owners = {}
    results = []
    for u in units:
        leaf = u.owner.rsplit(".", 1)[-1].casefold()
        focus = (u.path, u.start) in marked or (
            (u.path, leaf) in destinations and u.role in ("definition", "class"))
        matches = u.names & intent.identifiers
        exact = matches & intent.exact
        if not (matches or u.words or u.literal or focus):
            continue
        if u.owner not in owners:
            owners[u.owner] = set(tokens(u.owner)) & intent.words
        reasons = []
        if exact:
            reasons.append("identifier")
        if u.literal:
            reasons.append("literal")
        if focus:
            reasons.append("local_edge")
        if u.words or matches:
            reasons.append("lexical")
        if policy.lexical:
            value = len(u.words) * 6 + len(matches) * 2 + int(u.literal)
        else:
            value = sum(weight[t] for t in u.words) + min(9, 3 * len(matches))
            value += 20 * len(exact) + 20 * u.literal + 15 * focus
            value += min(8, 2 * len(owners[u.owner])) + 4 * (leaf in intent.identifiers)
            value += max(0, 4 - order[u.path])
            value += 6 * bool(intent.identifiers & u.calls)
            if u.role in ("definition", "class") and leaf in intent.identifiers:
                value += 11
            if u.role == "doc" and not u.literal:
                value = max(1, value // 2)
            if u.role == "import" and "dependency" not in kinds:
                value = max(1, value - 5)
            bonus = _role(u, kinds) if kinds else 0
            if kinds and u.path.startswith("tests/") and kinds & {"test", "impact"}:
                bonus += 7
            if bonus:
                reasons.append("intent")
                value += bonus
        coverage = u.words | exact | {"role:" + u.role, "file:" + u.path}
        results.append(Scored(u, max(1, value), tuple(reasons), coverage))
    return sorted(results, key=lambda x: (-x.score, order[x.unit.path], x.unit.start,
                                          x.unit.end, x.unit.role))
