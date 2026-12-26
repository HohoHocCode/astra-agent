"""Bounded, immutable inputs for read-only analysis of synthetic Python packages."""
from __future__ import annotations

import ast
from dataclasses import dataclass
import hashlib
import re
from types import MappingProxyType

from .protocol import AstraError, require

SOURCE = re.compile(r"(?:src|tests)/(?:[A-Za-z_]\w*/)*[A-Za-z_]\w*\.py", re.ASCII)
DEFS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


@dataclass(frozen=True)
class Symbol:
    name: str
    kind: str
    start: int
    end: int


def _symbol(node, parent=""):
    start = min([node.lineno, *(d.lineno for d in node.decorator_list)])
    kind = "class" if isinstance(node, ast.ClassDef) else ("method" if parent else "function")
    return Symbol(parent + node.name, kind, start, node.end_lineno)


def module_name(path):
    return path.removeprefix("src/")[:-3].replace("/", ".").removesuffix(".__init__")


def fingerprint(files):
    digest = hashlib.sha256()
    for key, value in sorted(files.items()):
        for item in (key, value):
            data = item.encode()
            digest.update(len(data).to_bytes(8, "big"))
            digest.update(data)
    return digest.hexdigest()


class RepositoryIndex:
    def __init__(self, files):
        require(type(files) is dict and 0 < len(files) <= 129, "invalid_snapshot")
        total = 0
        kinds, modules = {}, {}
        for path, body in files.items():
            require(type(path) is str and len(path) <= 240 and
                    (SOURCE.fullmatch(path) or path == "pyproject.toml"), "path_not_available")
            require(type(body) is str and "\0" not in body and "\r" not in body, "invalid_source")
            try:
                length = len(body.encode())
            except UnicodeError:
                raise AstraError("invalid_utf8") from None
            total += length
            require(length <= 65536 and total <= 2 * 1024 * 1024, "snapshot_limit")
            if path.endswith(".py"):
                module = module_name(path)
                require(module and module not in modules, "ambiguous_module")
                modules[module] = path
                kinds[path] = "test" if path.startswith("tests/") else "source"
            else:
                kinds[path] = "config"
        require(0 < len(modules) <= 128, "snapshot_limit")
        require(len({p.casefold() for p in files}) == len(files), "ambiguous_module")
        self.files = MappingProxyType(dict(sorted(files.items())))
        self.kinds = MappingProxyType(kinds)
        self.modules = MappingProxyType(modules)
        self.digest = fingerprint(self.files)
        self.size = total
        self.symbols, self.imports, self.edges = {}, {}, {}
        self.unknown = set()
        for path in sorted(modules.values()):
            self._parse(path)

    def _parse(self, path):
        from .dependency_graph import scan
        try:
            tree = ast.parse(self.files[path])
        except (SyntaxError, ValueError, RecursionError):
            raise AstraError("invalid_syntax") from None
        rows = []
        for node in tree.body:
            if isinstance(node, DEFS):
                rows.append(_symbol(node))
                if isinstance(node, ast.ClassDef):
                    rows.extend(_symbol(child, node.name + ".") for child in node.body
                                if isinstance(child, DEFS))
        self.symbols[path] = tuple(rows)
        self.imports[path] = tuple((n.lineno, n.end_lineno) for n in tree.body
                                   if isinstance(n, (ast.ImportFrom, ast.Import)))
        self.edges[path] = scan(self, path, tree)

    def assert_same(self, files):
        require(fingerprint(files) == self.digest, "snapshot_changed")

    def lines(self, path, start, end):
        require(path in self.files, "path_not_available")
        # Python AST line positions use physical newlines, not arbitrary Unicode separators.
        lines = self.files[path].split("\n")
        require(1 <= start <= end <= len(lines), "invalid_range")
        return "\n".join(lines[start-1:end])

    def summary(self):
        return {"python_files": len(self.modules), "bytes": self.size,
                "symbols": sum(map(len, self.symbols.values())),
                "sources": sum(v == "source" for v in self.kinds.values()),
                "tests": sum(v == "test" for v in self.kinds.values()),
                "configs": sum(v == "config" for v in self.kinds.values()),
                "unknown": sorted(self.unknown), "snapshot": self.digest}
