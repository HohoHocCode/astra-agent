"""Static indexing of top-level Python symbols and direct calls in the checkout fixture."""
from __future__ import annotations

import ast
from collections import defaultdict
from pathlib import PurePosixPath

from .protocol import AstraError, require


class ProjectIndex:
    def __init__(self, files: dict[str, str]):
        self.modules = {PurePosixPath(path).stem: path for path in files if path.startswith("src/")}
        self.symbols = {}
        self.dependencies = {}
        self.calls = defaultdict(list)
        self.unknown = set()
        for path, text in sorted(files.items()):
            if not path.endswith(".py"):
                continue
            try:
                tree = ast.parse(text)
            except SyntaxError:
                raise AstraError("invalid_syntax") from None
            self.symbols[path] = [
                {"name": node.name, "line": node.lineno, "kind": type(node).__name__}
                for node in tree.body
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            ]
            self._index(path, tree)

    def _index(self, path, tree):
        imports, aliases, dependencies = {}, {}, set()
        local = {row["name"] for row in self.symbols[path]}
        for node in tree.body:
            if isinstance(node, ast.ImportFrom):
                origin = self.modules.get(node.module)
                if node.level or origin is None or any(item.name == "*" for item in node.names):
                    self.unknown.add(path)
                    continue
                dependencies.add(origin)
                for item in node.names:
                    imports[item.asname or item.name] = (origin, item.name)
            elif isinstance(node, ast.Import):
                for item in node.names:
                    origin = self.modules.get(item.name)
                    if origin is None:
                        self.unknown.add(path)
                    else:
                        aliases[item.asname or item.name] = origin
                        dependencies.add(origin)
        self.dependencies[path] = sorted(dependencies)
        for node in ast.walk(tree):
            if isinstance(node, (ast.ImportFrom, ast.Import)) and node not in tree.body:
                self.unknown.add(path)
            if not isinstance(node, ast.Call):
                continue
            fn = node.func
            target = None
            if isinstance(fn, ast.Name):
                if fn.id in imports:
                    target = imports[fn.id]
                elif fn.id in local:
                    target = path, fn.id
                elif fn.id not in {"ValueError", "type", "AssertionError"}:
                    self.unknown.add(path)
            elif (isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name)
                  and fn.value.id in aliases):
                target = aliases[fn.value.id], fn.attr
            else:
                self.unknown.add(path)
            if target:
                self.calls[target].append({"path": path, "line": node.lineno})

    def list_symbols(self, path):
        require(path in self.symbols, "path_not_available")
        return {"symbols": self.symbols[path]}

    def find_definition(self, symbol):
        matches = [{"path": path, **entry} for path, entries in self.symbols.items()
                   for entry in entries if entry["name"] == symbol]
        require(matches, "symbol_not_found")
        require(len(matches) == 1, "ambiguous_symbol")
        return matches[0]

    def find_references(self, symbol):
        definition = self.find_definition(symbol)
        rows = self.calls[definition["path"], symbol]
        return {"references": sorted(rows, key=lambda r: (r["path"], r["line"])),
                "unknown": sorted(self.unknown)}

    def get_dependencies(self, path):
        require(path in self.dependencies, "path_not_available")
        return {"imports": self.dependencies[path],
                "status": "unknown" if path in self.unknown else "static"}

    def get_impact(self, symbol):
        origin = self.find_definition(symbol)["path"]
        impacted = {origin}
        while True:
            callers = {p for p, deps in self.dependencies.items() if impacted.intersection(deps)}
            if callers <= impacted:
                break
            impacted.update(callers)
        return {"source": sorted(p for p in impacted if p.startswith("src/")),
                "tests": sorted(p for p in impacted if p.startswith("tests/")),
                "unknown": sorted(self.unknown)}
