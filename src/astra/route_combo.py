"""Fresh CPU follow-up. Preserve the old route study and its Check partition."""
from __future__ import annotations

from collections import Counter
from random import Random
from time import perf_counter_ns
from types import MappingProxyType

from .protocol import require
from .route_cases import ENTRY, L, SHAPES, ZONES, Oracle, Problem, _nodes, _seed, _shape
from .route_memory import Experience
from .route_search import Topology, search

# Eight different trees using the same restricted Python grammar.
TREES = (
    (L, L, L),
    (L, (L, L), L),
    ((L, L), L, L),
    ((L, (L, L)), (L, L)),
    ((L, L, L), (L,), L),
    (((L, L),), ((L, L),)),
    ((L,), L, L, L, L, L),
    ((((L, L), L),), L),
)
SIZE = {"dev": 32, "confirm": 128}
POLICIES = ("reserved", "prefer6", "first6", "first12")
CHANGES = ("same", "rename", "refresh", "drift")
CAPS = (4, 6, 12)


def fresh(split, index, revision="same", cap=6):
    require(split in SIZE and type(index) is int and 0 <= index < SIZE[split],
            "combo_index")
    require(revision in CHANGES and cap in CAPS, "combo_design")
    tree = TREES[index % 8]
    require(tree not in [s for _, s in SHAPES], "repeated_tree")
    paths = list(_nodes(tree))
    leaves = [pos for pos in paths if not _shape(tree, pos)]
    seed = _seed("composition", split, index)
    rand = Random(seed)
    # Neither advice nor ranking receives the seed, origin, revision or correct branch.
    zone = rand.choice(ZONES)
    chosen = rand.randrange(len(leaves))
    destination = leaves[chosen]
    if index // 8 % 8 == 3:
        destination = None
    active = destination
    if destination is not None and revision == "drift":
        active = leaves[(chosen + 1) % len(leaves)]
    directory = Random(_seed(seed, revision == "rename"))
    modules = {pos: f"m{token}" for pos, token in
               zip(paths, directory.sample(range(1000, 9999), len(paths)), strict=True)}
    modules[()] = "dispatch"
    answer, proof = "NONE", set()
    files = {}
    for pos in paths:
        name = f"src/{modules[pos]}.py"
        if active is None or active[:len(pos)] == pos:
            proof.add(name)
        children = _shape(tree, pos)
        if children:
            links = [modules[pos + (i,)] for i in range(len(children))]
            lines = [f"from {module} import lookup as provider{i}" for i, module in enumerate(links)]
            advice = "unknown"
            if len(links) > 1 and rand.randrange(4) != 0:
                offset = rand.randrange(len(links))
                if destination is not None and destination[:len(pos)] == pos and rand.randrange(2):
                    offset = destination[len(pos)]
                advice = links[offset]
            expression = " or ".join(f"provider{i}(zone)" for i in range(len(links)))
            lines += [f"# hint for {zone}: {advice}", "", "def lookup(zone):",
                      "    return " + expression]
        else:
            other = rand.choice(tuple(x for x in ZONES if x != zone))
            tag = zone if pos == active else other
            number = _seed(seed, pos, revision == "refresh") % 9_000_000 + 1_000_000
            code = f"K{number}"
            lines = ["def lookup(zone):", f"    if zone == '{tag}':",
                     f"        return '{code}'", "    return None"]
            if pos == active:
                answer = f"{code} {name}:3"
        files[name] = "\n".join(lines) + "\n"
    files["src/unused.py"] = (f"def lookup(zone):\n    if zone == '{zone}':\n"
                              "        return 'K0000000'\n    return None\n")
    require(ENTRY in files and proof, "combo_fixture")
    return Problem(MappingProxyType(files), zone, cap), Oracle(answer, frozenset(proof))


def learn(problem, graph):
    """Remember only a path actually reached by the ordinary reserved policy."""
    run = search(problem, "reserved", topology=graph)
    store = Experience("exact", None)
    store.save(graph, problem, run)
    return run, store


def compose(problem, graph, name, stores):
    require(name in POLICIES, "combo_policy")
    if name == "reserved":
        return search(problem, name, topology=graph), False, False
    hint = stores[12 if name == "first12" else 6].load(graph, problem)
    path = hint.path if hint else None
    priority = path is not None and len(path) + 1 <= problem.calls
    mode = "prefix" if priority and name != "prefer6" else "reserved"
    plan = search(problem, mode, preference=path if priority else None, topology=graph)
    return plan, hint is not None, priority


def evaluate(split):
    """Only the scorer sees labels. Never save any hint between origins."""
    require(split in SIZE, "combo_split")
    seeds = {str(c): Counter() for c in (6, 12)}
    results = {str(cap): {r: {n: Counter() for n in POLICIES} for r in CHANGES} for cap in CAPS}
    for index in range(SIZE[split]):
        stores = {}
        for cap in (6, 12):
            task, oracle = fresh(split, index, cap=cap)
            graph = Topology(task)
            route, store = learn(task, graph)
            stores[cap] = store
            seeds[str(cap)].update(tasks=1, reads=len(route.reads), writes=store.writes,
                                   success=int(oracle.score(route.response, route.reads)["ok"]),
                                   save_ns=store.elapsed_ns)
        for i, revision in enumerate(CHANGES):
            for cap in CAPS:
                task, oracle = fresh(split, index, revision, cap)
                graph = Topology(task)
                decisions = {}
                for step in range(len(POLICIES)):
                    name = POLICIES[(index + i + step) % len(POLICIES)]
                    start = perf_counter_ns()
                    route, hit, used = compose(task, graph, name, stores)
                    elapsed = perf_counter_ns() - start
                    grade = oracle.score(route.response, route.reads)
                    require(len(route.reads) <= cap and not (route.response and not grade["ok"]),
                            "combo_evidence")
                    require(not hit or revision == "same", "stale_hint")
                    decisions[name] = (int(grade["ok"]), len(route.reads), hit, used, elapsed)
                control, cost = decisions["reserved"][:2]
                for name, (ok, reads, hit, used, elapsed) in decisions.items():
                    results[str(cap)][revision][name].update(
                        tasks=1, success=ok, helpful=int(ok > control), harmful=int(ok < control),
                        reads=reads, saved=cost - reads, more=int(reads > cost),
                        hits=int(hit), used=int(used), ns=elapsed)
    return dict(split=split, seeds=seeds, results=results,
                probes=SIZE[split] * len(CAPS) * len(CHANGES) * len(POLICIES),
                adopted=False)
