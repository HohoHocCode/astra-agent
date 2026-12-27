"""Ablate recovery on the new bounded provider trees. No imports or execution of sources."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .protocol import require
from .repository_index import RepositoryIndex, fingerprint
from .route_cases import ENTRY, Problem

POLICIES = ("root", "attempt", "middle", "prefix", "indirect", "rank", "budget", "early",
            "reserved")


@dataclass(frozen=True)
class Route:
    response: str = field(repr=False)
    reads: tuple[str, ...]
    misses: tuple[tuple[int, ...], ...]
    hit: tuple[int, ...] | None
    replans: int
    pruned: int
    stopped: bool

    @property
    def unique(self):
        return tuple(dict.fromkeys(self.reads))


class Topology:
    """Existing Astra index exposes static calls only. Hint and value require a paid read."""

    def __init__(self, problem: Problem):
        index = RepositoryIndex(dict(problem.files))
        self.digest = index.digest
        self.paths = {}
        self.children = {}
        self.distance = {}

        def visit(path, pos):
            require(path not in self.paths.values() and len(pos) < 8, "invalid_tree")
            self.paths[pos] = path
            # Calls on the same line are alphabetized in the static index. Import order
            # is the user-visible fallback order in the registered fixture templates.
            imports = index.edges[path][0]
            names = re.findall(r"(?m)^from (\w+) import lookup as provider\d+$",
                               index.lines(path, 1, max(1, len(imports))))
            targets = [index.modules[name] for name in names]
            require(set(imports) == set(targets), "unresolved_edge")
            options = tuple(pos + (n,) for n in range(len(targets)))
            self.children[pos] = options
            for k, child in zip(options, targets):
                visit(child, k)
            self.distance[pos] = 1 + min((self.distance[k] for k in options), default=0)

        visit(ENTRY, ())
        self.shape = tuple(len(opts) for opts in self.children.values())


def decode_leaf(source, zone, path):
    match = re.fullmatch(r"def lookup\(zone\):\n    if zone == '([a-z]+)':\n"
                         r"        return '(K[0-9]{7})'\n    return None\n", source)
    require(match, "unknown_provider")
    return f"{match[2]} {path}:3" if match[1] == zone else None


def hint(source):
    match = re.search(r"(?m)^# hint for [a-z]+: (m\d+)$", source)
    return f"src/{match[1]}.py" if match else None


def reserve(graph, cap):
    """Cover every leaf root-restart can reach if all previous probes miss.

    This is a topology-only counterfactual. Charge the control a fresh path from
    the root on every attempt. Only complete paths can produce a certificate.
    """
    required = set()
    for pos in graph.children[()]:
        while graph.children[pos]:
            pos = graph.children[pos][0]
        if len(pos) + 1 > cap:
            break
        cap -= len(pos) + 1
        required.update(pos[:i] for i in range(len(pos) + 1))
    return required


def search(problem: Problem, policy="early", *, preference=None, avoid=(), choose=None,
           topology=None):
    """All re-reads cost one, even on failure. Memory changes order only.

    'root' abandons the current top-level provider on a miss. 'attempt' keeps
    alternatives and cycles through root branches. 'middle' prefers a nearby
    sibling. Both replay a path from the root. 'prefix' retains current evidence.
    Later rows add independent activation flags to the same traversal.
    """
    require(policy in POLICIES, "unknown_policy")
    graph = topology or Topology(problem)
    if topology is not None:
        require(graph.digest == fingerprint(problem.files), "snapshot_changed")
    phase = POLICIES.index(policy)
    mid, keep = phase >= 2, phase >= 3
    limit, reads, misses = problem.calls, [], []
    reserved = reserve(graph, limit) if policy == "reserved" else set()
    frontier, sources = [()], {}
    hit = None
    answer = ""
    pruned = replans = 0
    stopped = False
    last = ()
    restarting = False

    def read(pos):
        path = graph.paths[pos]
        reads.append(path)
        sources[pos] = problem.files[path]

    def cost(pos):
        replay = len(pos) if restarting and not keep else 0
        return replay + graph.distance[pos]

    def priority(pos):
        parent = pos[:-1]
        suggested = hint(sources.get(parent, ""))
        attempts = sum(m[:1] == pos[:1] for m in misses)
        affinity = sum(pos[:n] == last[:n] for n in range(1, len(pos)))
        return (
            int(preference is not None and pos != preference[:len(pos)]),
            int(pos in avoid),
            int(phase >= 5 and suggested is not None and graph.paths[pos] != suggested),
            graph.distance[pos] if phase == 4 else 0,
            -affinity if mid else attempts if phase == 1 and restarting else 0,
            -len(pos),
        )

    while frontier and len(reads) < limit:
        if phase >= 6:
            affordable = [p for p in frontier if cost(p) <= limit - len(reads)]
            if affordable or phase >= 7:
                pruned += len(frontier) - len(affordable)
                frontier = affordable
            if not frontier:
                stopped = True
                break
        needed = reserved.difference(sources)
        eligible = [p for p in frontier if len(needed - {p}) < limit - len(reads)]
        require(eligible, "lost_control_path")
        ranked = sorted(eligible, key=priority)
        equal = [p for p in ranked if priority(p) == priority(ranked[0])]
        pos = ranked[0]
        if choose and len(equal) > 1:
            selected = choose(tuple(graph.paths[p] for p in equal),
                              {graph.paths[k]: v for k, v in sources.items()}, limit - len(reads))
            pos = next((p for p in equal if graph.paths[p] == selected), pos)
        frontier.remove(pos)
        if restarting:
            replans += 1
            if not keep:
                for n in range(len(pos)):
                    if len(reads) >= limit:
                        break
                    read(pos[:n])
        if len(reads) >= limit:
            break
        read(pos)
        last = pos
        children = graph.children[pos]
        restarting = not children
        if children:
            frontier[:0] = children
            continue
        value = decode_leaf(sources[pos], problem.zone, graph.paths[pos])
        if value:
            hit, answer = pos, value
            break
        misses.append(pos)
        if phase == 0:
            frontier = [p for p in frontier if p[:1] != pos[:1]]
    if not answer and len(sources) == len(graph.paths):
        answer = "NONE"
    return Route(answer, tuple(reads), tuple(misses), hit, replans, pruned, stopped)
