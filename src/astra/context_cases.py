"""Registered navigation evidence. This module belongs to the scorer, never to ranking."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import hashlib
import json
import re

from .protocol import require
from .repo_provider import project_from_files, question
from .repo_sources import load_project

GROUPS = ("definition", "caller", "dependency", "bug", "impact", "test")
PUBLIC = ("blinker", "hooks")
PINS = {
    "synthetic.dev": (
        "6d28869be2a5e4d27a2e2aa476e177737bf8ab20cbb5d6f1aa610087bccc349f",
        "de6671bbd1f57e837d72e82bab4d8447af26fcedb244d754e29c30c756509d6a"),
    "blinker.dev": (
        "c5586d44e9925a97855c92a72ac589d1bcb04570a1996c9d27f057edef73797f",
        "9a6624f42674cd19cac0ce25c618034e37753f6279583b27835740ad4e5d8d7e"),
    "blinker.check": (
        "c5586d44e9925a97855c92a72ac589d1bcb04570a1996c9d27f057edef73797f",
        "04a76e8ec2a575a0a1bf441554c1b315618082f9a72989f1323c5de634e85fe2"),
    "hooks.dev": (
        "700609670403e0712f91e7034afc5d41826e55bfa1d40b5c675d9e11996f6627",
        "31638b45b8e7aeecd4e7fe3822fa1e375d7b13f52464ae069a5b2c55caa5957a"),
    "hooks.check": (
        "700609670403e0712f91e7034afc5d41826e55bfa1d40b5c675d9e11996f6627",
        "559858dd03f2f5228cdf672d3fdb3198db62bd56fe78ce15d3ca3ae7675d82c4"),
}


@dataclass(frozen=True)
class Case:
    key: str
    group: str
    query: str
    anchors: tuple[tuple[str, int, str], ...]
    ranges: tuple[tuple[str, int, int], ...]

    @property
    def required(self):
        return frozenset((p, n) for p, n, _ in self.anchors)

    def validate(self, index):
        require(self.group in GROUPS and question(self.query) and self.anchors, "invalid_case")
        require(len(self.required) == len(self.anchors), "duplicate_anchor")
        covered = set()
        for path, start, end in self.ranges:
            require(path in index.symbols and type(start) is type(end) is int and
                    1 <= start <= end <= index.files[path].count("\n") + 1, "invalid_relevance")
            for line in range(start, end + 1):
                require((path, line) not in covered, "overlapping_labels")
                covered.add((path, line))
        for path, n, excerpt in self.anchors:
            require(type(n) is int and (path, n) in covered and isinstance(excerpt, str)
                    and excerpt.strip() and len(excerpt) <= 50
                    and excerpt in index.lines(path, n, n), "invalid_anchor")


def dataset(name, split):
    if name == "synthetic":
        require(split == "dev", "unknown_split")
        from . import context_synthetic
        project = project_from_files("fixture", context_synthetic.files())
        rows = context_synthetic.tasks()
    else:
        require(name in PUBLIC and split in ("dev", "check"), "unknown_split")
        if name == "blinker":
            from . import context_blinker as register
        else:
            from . import context_hooks as register
        rows = register.DEV if split == "dev" else register.CHECK
        project = load_project(name)
    project.check()
    cases = tuple(Case(*r) for r in rows)
    expected = 24 if name == "synthetic" else 8 if split == "dev" else 12
    prefix = {"synthetic": "S", "blinker": "B", "hooks": "P"}[name] + split[0].upper()
    require({c.key for c in cases} == {f"{prefix}{i:02d}" for i in range(1, expected + 1)}
            and len(cases) == expected, "case_inventory")
    counts = Counter(c.group for c in cases)
    require(set(counts) == set(GROUPS) and (expected == 8 or
            all(n == expected // 6 for n in counts.values())), "case_groups")
    for c in cases:
        c.validate(project.index)
    raw = json.dumps([vars(c) for c in cases], ensure_ascii=False,
                     sort_keys=True, separators=(",", ":")).encode()
    require(PINS[name + "." + split] == (project.index.digest, hashlib.sha256(raw).hexdigest()),
            "register_changed")
    return project, cases


def registration():
    """Validate the input register without computing a ranking or constructing a brief."""
    from .repo_tasks import tasks
    result, queries = {}, set()
    norm = lambda q: " ".join(re.findall(r"\w+", q.casefold()))
    for name in ("synthetic", *PUBLIC):
        previous = tasks("fixture" if name == "synthetic" else name)
        queries.update(norm(c.query) for c in previous)
        old = {frozenset((p, n) for p, n, _ in c.anchors) for c in previous}
        for split in (("dev",) if name == "synthetic" else ("dev", "check")):
            project, cases = dataset(name, split)
            for c in cases:
                require(norm(c.query) not in queries, "duplicate_question")
                require(c.required not in old, "duplicate_target")
                old.add(c.required)
                queries.add(norm(c.query))
            label = name + "." + split
            result[label] = dict(
                count=len(cases), groups=dict(sorted(Counter(c.group for c in cases).items())),
                snapshot=project.index.digest, register_sha256=PINS[label][1])
    return result
