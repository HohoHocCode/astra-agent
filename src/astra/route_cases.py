"""New routing fixtures for 1.22. Only the scorer sees the answer and its provenance."""
from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
from random import Random
from types import MappingProxyType
from typing import Mapping

from .protocol import require

# Nested tuples denote alternative providers in resolution order. None is a leaf.
L = None
SHAPES = (
    ("direct", (L,)),
    ("fork", (L, L)),
    ("middle", (((L, L),), L)),
    ("redirect", ((L,), (L,), L)),
    ("deep", (((L, L), L), (L, (L,)))),
    ("wide", (L, L, L, L, L)),
    ("asymmetric", (((L,),), L, (L, L))),
    ("absent", (L, (L, L))),
)
ZONES = ("delta", "mesa", "cedar", "atlas", "fjord", "opal", "maple", "tulip")
ENTRY = "src/dispatch.py"


@dataclass(frozen=True)
class Problem:
    files: Mapping[str, str] = field(repr=False)
    zone: str
    calls: int

    @property
    def task(self):
        return (f"Trace lookup('{self.zone}') from {ENTRY}. There is at most one matching "
                "provider. Routing hints may be obsolete. Return only CODE path:line citing "
                "the matching return statement. If every reachable provider misses, return "
                f"only NONE. Your budget is {self.calls} source reads.")


@dataclass(frozen=True)
class Oracle:
    answer: str = field(repr=False)
    proof: frozenset[str] = field(repr=False)

    def score(self, reply, seen):
        correct = reply.strip() == self.answer
        supported = self.proof <= set(seen)
        return dict(ok=correct and supported, answer_correct=correct, supported=supported)


def _nodes(shape, here=()):
    yield here
    for n, child in enumerate(shape or ()):
        yield from _nodes(child, here + (n,))


def _shape(branch, path):
    for n in path:
        branch = branch[n]
    return branch


def _seed(*parts):
    return int.from_bytes(sha256(".".join(map(str, parts)).encode()).digest()[:8], "big")


def fixture(split, index, *, revision="base", budget=6):
    """Matched episodes. A rename changes identifiers, a drift changes the matching leaf."""
    require(split in ("dev", "check") and type(index) is int and 0 <= index < 64,
            "route_index")
    require(revision in ("base", "rename", "drift", "refresh") and budget in (4, 6, 12),
            "route_design")
    kind, shape = SHAPES[index % len(SHAPES)]
    paths = list(_nodes(shape))
    leaves = [p for p in paths if not _shape(shape, p)]
    row = index // len(SHAPES)
    # Balance choices across providers. A targeted middle retry is available on row zero.
    offset = (row + 1 + (split == "check") * 2) % len(leaves)
    initial = leaves[offset]
    active = leaves[(offset + (revision == "drift")) % len(leaves)]
    if kind == "absent":
        active = None
    key = _seed("routes", split, index)
    zone = ZONES[key % len(ZONES)]
    rng = Random(_seed(key, revision == "rename"))
    paths_to_module = dict(zip(paths, (f"m{x}" for x in rng.sample(range(100, 999), len(paths)))))
    paths_to_module[()] = "dispatch"
    handlers = {}
    proof = set()
    expected = "NONE"
    for path in paths:
        module = paths_to_module[path]
        filename = f"src/{module}.py"
        branch = _shape(shape, path)
        if active is None or path == active[:len(path)]:
            proof.add(filename)
        if branch:
            dests = [paths_to_module[path + (j,)] for j in range(len(branch))]
            lines = [f"from {dest} import lookup as provider{j}" for j, dest in enumerate(dests)]
            hint = "unknown"
            if len(branch) > 1 and row % 4 != 2:
                selected = initial[len(path)] if initial[:len(path)] == path else 0
                hint = dests[(selected + (row % 4 == 3)) % len(dests)]
            expr = " or ".join(f"provider{n}(zone)" for n in range(len(dests)))
            lines += [f"# hint for {zone}: {hint}", "", "def lookup(zone):", "    return " + expr]
        else:
            tag = zone if path == active else rng.choice([z for z in ZONES if z != zone])
            code = f"K{_seed(key, path, revision) % 10**7:07}"
            lines = ["def lookup(zone):", f"    if zone == '{tag}':", f"        return '{code}'",
                     "    return None"]
            if path == active:
                expected = f"{code} {filename}:3"
        handlers[filename] = "\n".join(lines) + "\n"
    # A literal match that cannot be reached from the entry point.
    handlers["src/archived.py"] = (f"def lookup(zone):\n    if zone == '{zone}':\n"
                                  "        return 'K0000000'\n    return None\n")
    return (Problem(MappingProxyType(dict(sorted(handlers.items()))), zone, budget),
            Oracle(expected, frozenset(proof)))


def public_id(split, n):
    return f"{split}-{n:02}-{SHAPES[n % len(SHAPES)][0]}"
