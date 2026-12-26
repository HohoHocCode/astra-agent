"""Resolve unambiguous static import and call edges. Never import indexed modules."""
import ast
from collections import defaultdict
from .protocol import require
from .repository_index import module_name


def scan(index, path, tree):
    package = module_name(path).split(".")
    if not path.endswith("/__init__.py"):
        package.pop()
    aliases, deps, calls = {}, set(), []
    local = {sym.name for sym in index.symbols[path]}
    unknown = index.unknown
    for node in tree.body:
        if not isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        prefix = ""
        if isinstance(node, ast.ImportFrom):
            if node.level > len(package):
                unknown.add(path)
                continue
            parts = package[:len(package) + 1 - node.level] if node.level else []
            prefix = ".".join(parts + ([node.module] if node.module else []))
        for item in node.names:
            full = f"{prefix}.{item.name}" if prefix else item.name
            name = item.asname or item.name
            if full in index.modules:
                dest, member = index.modules[full], None
            elif prefix in index.modules and item.name != "*":
                dest, member = index.modules[prefix], item.name
            else:
                unknown.add(path)
                continue
            deps.add(dest)
            if name in aliases or name in local:
                aliases[name] = None
                unknown.add(path)
            else:
                aliases[name] = (dest, member)
    shadowed = {n.arg for n in ast.walk(tree) if isinstance(n, ast.arg)}
    shadowed.update(n.id for n in ast.walk(tree)
                    if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store))
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)) and node not in tree.body:
            unknown.add(path)
        if not isinstance(node, ast.Call):
            continue
        fn, attrs = node.func, []
        while isinstance(fn, ast.Attribute):
            attrs.insert(0, fn.attr)
            fn = fn.value
        if not isinstance(fn, ast.Name) or fn.id in shadowed:
            unknown.add(path)
            continue
        full = ".".join([fn.id, *attrs])
        key = full.rpartition(".")[0] if attrs else full
        ref = aliases.get(key)
        if ref and ((attrs and ref[1] is None) or (not attrs and ref[1])):
            calls.append((ref[0], ref[1] or attrs[-1], node.lineno))
        elif full in local and full not in aliases:
            calls.append((path, full, node.lineno))
        elif attrs or fn.id not in {"sum", "max", "min", "dict", "len", "isinstance", "ValueError"}:
            unknown.add(path)
    return tuple(sorted(deps)), tuple(sorted(calls))


class Graph:
    def __init__(self, index):
        self.index = index
        self.forward, self.reverse = {}, {p: set() for p in index.edges}
        self.callers = defaultdict(list)
        self.callees = {p: [] for p in index.edges}
        for path, (deps, calls) in index.edges.items():
            self.forward[path] = set(deps)
            for dep in deps:
                self.reverse[dep].add(path)
            for dest, symbol, line in calls:
                if sum(s.name == symbol for s in index.symbols[dest]) != 1:
                    index.unknown.add(path)
                    continue
                self.callers[dest, symbol].append((path, line))
                self.callees[path].append((dest, symbol, line))

    def walk(self, path, depth=2, *, reverse=True):
        require(path in self.forward, "path_not_available")
        require(type(depth) is int and 1 <= depth <= 8, "invalid_depth")
        edges = self.reverse if reverse else self.forward
        seen, layer = {path}, {path}
        for _ in range(depth):
            layer = set().union(*(edges[p] for p in layer)) - seen
            seen.update(layer)
            if not layer:
                break
        return sorted(seen - {path})

    def cycles(self):
        # A module is cyclic exactly when a nonempty directed path leads back to it.
        result = []
        for path in sorted(self.forward):
            seen, todo = set(), [path]
            while todo:
                cur = todo.pop()
                if path in self.forward[cur]:
                    result.append(path)
                    break
                if cur not in seen:
                    seen.add(cur)
                    todo.extend(self.forward[cur] - seen)
        return result

    def describe(self, path):
        require(path in self.forward, "path_not_available")
        return {"path": path, "imports": sorted(self.forward[path]),
                "imported_by": sorted(self.reverse[path]), "impact": self.walk(path),
                "callees": self.callees[path],
                "callers": [{"symbol": name, "path": src, "line": line}
                            for (dest, name), rows in sorted(self.callers.items()) if dest == path
                            for src, line in rows],
                "unknown": path in self.index.unknown}
