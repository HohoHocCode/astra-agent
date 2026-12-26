"""Read-only planning tools and snapshot-bound, task-local evidence."""
from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib

from .investigation import ReadTools
from .plan_schema import TOOL_BYTES
from .protocol import require
from .repository_index import module_name
from .tools import Tool


def ref_for(path, name):
    return module_name(path) + ":" + name


class Catalog:
    """Attribute resolved call sites to the enclosing source definitions."""
    def __init__(self, engine):
        self.index = index = engine.index
        self.rows, self.edges = {}, {}
        self.forward, self.backward = defaultdict(set), defaultdict(set)
        for path, rows in index.symbols.items():
            counts = Counter(s.name for s in rows)
            for sym in rows:
                if counts[sym.name] == 1:
                    self.rows[ref_for(path, sym.name)] = (path, sym)
        for path, calls in engine.graph.callees.items():
            for dest, name, line in calls:
                owners = [s for s in index.symbols[path] if s.kind != "class"
                          and s.start <= line <= s.end]
                if len(owners) != 1:
                    continue
                src, end = ref_for(path, owners[0].name), ref_for(dest, name)
                if src in self.rows and end in self.rows:
                    self.edges[src, end] = line
                    self.forward[src].add(end)
                    self.backward[end].add(src)

    def source(self, ref):
        require(ref in self.rows, "symbol_not_found")
        path, sym = self.rows[ref]
        return {"ref": ref, "path": path, "start": sym.start, "end": sym.end,
                "text": self.index.lines(path, sym.start, sym.end),
                "snapshot": self.index.digest, "kind": self.index.kinds[path],
                "imports": sorted(self.index.edges[path][0]),
                "unknown": path in self.index.unknown,
                "callees": sorted(self.forward[ref]), "callers": sorted(self.backward[ref])}

    def link(self, src, dest):
        require((src, dest) in self.edges, "unverified_edge")
        return {"caller": src, "callee": dest, "path": self.rows[src][0],
                "line": self.edges[src, dest]}


class PlanningTools(ReadTools):
    def __init__(self, engine, query, method="graph", budget="compact"):
        self.catalog = Catalog(engine)
        super().__init__(engine, query, method, budget)

    def _extra_tools(self):
        ref = (("ref", str),)
        return {**super()._extra_tools(),
                "read_scope": Tool("Read a definition with module context.", ref, self.scope),
                "read_symbol": Tool("Read only a definition and direct connections.", ref,
                                    self.catalog.source)}

    def scope(self, ref):
        row = self.catalog.source(ref)
        return {**row, "module": self.engine.index.files[row["path"]]}


@dataclass(frozen=True)
class Evidence:
    id: str
    step: str
    task: str
    source: dict


class Ledger:
    def __init__(self, catalog, query):
        self.catalog = catalog
        self.task = hashlib.sha256(query.encode()).hexdigest()
        self.records = {}
        self.serial = 0

    def check(self, item):
        require(item.task == self.task and item.source == self.catalog.source(item.source["ref"]),
                "invalid_evidence")

    def add(self, step, source):
        self.serial += 1
        item = Evidence(f"E{self.serial:03}", step, self.task, source)
        self.check(item)
        require(step not in self.records, "duplicate_evidence")
        require(self.size(source) <= TOOL_BYTES, "budget_exhausted")
        self.records[step] = item

    def size(self, extra=None):
        # A method and its class can cover the same physical lines.
        spans = defaultdict(list)
        for row in [e.source for e in self.records.values()] + ([extra] if extra else []):
            spans[row["path"]].append((row["start"], row["end"]))
        total = 0
        for path, ranges in spans.items():
            merged = []
            for a, b in sorted(ranges):
                if merged and a <= merged[-1][1]:
                    merged[-1] = (merged[-1][0], max(merged[-1][1], b))
                else:
                    merged.append((a, b))
            total += sum(len(self.catalog.index.lines(path, a, b).encode()) for a, b in merged)
        return total

    def discard(self, steps):
        for step in steps:
            self.records.pop(step, None)

    def export(self):
        result = []
        for item in self.records.values():
            self.check(item)
            row = {k: v for k, v in item.source.items() if k != "text"}
            result.append({"id": item.id, "step": item.step, **row})
        return result
