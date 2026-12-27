"""Temporary ordering hints. Never cache answers, file contents or test outcomes."""
from __future__ import annotations

from dataclasses import dataclass
import json
import sqlite3
import time

from .protocol import require
from .route_search import Topology, search

MEMORIES = ("off", "ram", "sqlite", "exact", "structural", "selective", "negative", "dynamic")


@dataclass(frozen=True)
class Hint:
    path: tuple[int, ...] | None
    rejected: tuple[tuple[int, ...], ...]


class Experience:
    """Short-lived test store. SQLite is reopened between writes and reads."""

    def __init__(self, mode, directory):
        require(mode in MEMORIES, "unknown_memory")
        self.mode = mode
        self.records = {}
        self.writes = self.lookups = self.hits = 0
        self.elapsed_ns = 0
        self.disk = directory / "routes.sqlite" if mode == "sqlite" else None
        if self.disk:
            require(not self.disk.exists(), "store_exists")
            db = self.open()
            try:
                db.execute("CREATE TABLE episodes (k TEXT PRIMARY KEY, body TEXT NOT NULL)")
                db.commit()
            finally:
                db.close()

    def open(self):
        db = sqlite3.connect(self.disk, timeout=.5)
        db.execute("PRAGMA synchronous=FULL")
        db.execute("PRAGMA max_page_count=64")
        return db

    def key(self, graph, problem):
        if self.mode == "exact":
            return (graph.digest, problem.zone)
        if self.mode in ("ram", "sqlite"):
            return (tuple(graph.paths.values()), problem.zone)
        return (graph.shape, problem.zone)

    def save(self, graph, problem, route):
        if self.mode == "off":
            return
        if self.mode in ("selective", "dynamic") and (
                route.hit is None or not route.misses or len(route.reads) < 3):
            return
        if self.mode == "negative" and not route.misses:
            return
        if self.mode != "negative" and route.hit is None:
            return
        start = time.perf_counter_ns()
        key = self.key(graph, problem)
        hint = Hint(None, route.misses) if self.mode == "negative" else Hint(route.hit, ())
        if self.disk:
            db = self.open()
            try:
                db.execute("INSERT OR REPLACE INTO episodes VALUES(?, ?)",
                           (json.dumps(key), json.dumps(hint.path)))
                db.commit()
            finally:
                db.close()
        else:
            self.records[key] = hint
        self.writes += 1
        self.elapsed_ns += time.perf_counter_ns() - start

    def load(self, graph, problem):
        if self.mode == "off" or (self.mode == "dynamic" and
                                  (max(graph.shape) < 2 or len(graph.paths) <= problem.calls)):
            return None
        start = time.perf_counter_ns()
        self.lookups += 1
        key = self.key(graph, problem)
        if self.disk:
            db = self.open()
            try:
                db.execute("PRAGMA query_only=ON")
                row = db.execute("SELECT body FROM episodes WHERE k = ?", (json.dumps(key),)).fetchone()
            finally:
                db.close()
            answer = Hint(tuple(json.loads(row[0])), ()) if row else None
        else:
            answer = self.records.get(key)
        self.hits += int(answer is not None)
        self.elapsed_ns += time.perf_counter_ns() - start
        return answer


def replay(problem, memory, *, policy="prefix"):
    graph = Topology(problem)
    advice = memory.load(graph, problem)
    return search(problem, policy, preference=advice.path if advice else None,
                  avoid=advice.rejected if advice else (), topology=graph)
