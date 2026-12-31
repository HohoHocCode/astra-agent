"""Collect bounded, line-addressed Python statements without importing the project."""
from __future__ import annotations

import ast
from dataclasses import dataclass
import re

from .context_intent import WORD
from .protocol import AstraError, require
from .repository_index import DEFS
from .task_analyzer import tokens

BLOCK = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith,
         ast.Match, ast.Try, ast.TryStar, ast.ExceptHandler)
MAX_UNITS = 1536
MAX_BLOCK_LINES = 18
CALL = re.compile(r"\b([^\W\d]\w*)\s*\(")


@dataclass(frozen=True, slots=True)
class Unit:
    path: str
    owner: str
    head: tuple[int, int] | None
    stop: int
    guard: tuple[int, int] | None
    start: int
    end: int
    role: str
    words: frozenset[str]
    names: frozenset[str]
    calls: frozenset[str]
    literal: bool


def kind(node):
    if isinstance(node, DEFS):
        return "class" if isinstance(node, ast.ClassDef) else "definition"
    if isinstance(node, (ast.Import, ast.ImportFrom)):
        return "import"
    if isinstance(node, (ast.Try, ast.TryStar, ast.ExceptHandler, ast.Raise)):
        return "error"
    if isinstance(node, BLOCK):
        return "condition"
    if isinstance(node, ast.Assert):
        return "assert"
    if isinstance(node, ast.Return):
        return "return"
    if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
        return "assign"
    if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
        return "doc"
    return "statement"


def _bounds(node):
    a, b = node.lineno, node.end_lineno
    if isinstance(node, DEFS):
        a = min([a, *(d.lineno for d in node.decorator_list)])
    if isinstance(node, DEFS + BLOCK):
        first = node.cases[0].pattern if isinstance(node, ast.Match) else node.body[0]
        # A decorator belongs to the child, even when it is the first class member.
        first_line = min([first.lineno, *(d.lineno for d in getattr(first, "decorator_list", ()))])
        b = max(node.lineno, first_line - 1)
        if isinstance(node, ast.ExceptHandler) and node.type:
            b = max(b, node.type.end_lineno)
    return a, b


def statements(index, path, intent):
    """One bounded pass per file. A truncated scan is observable in the result."""
    require(path in index.symbols, "path_not_available")
    body = index.files[path]
    try:
        tree = ast.parse(body)
    except (SyntaxError, ValueError, RecursionError):
        raise AstraError("invalid_syntax") from None
    lines = body.split("\n")
    records = []
    stack = [(tree, "", None, len(lines), None)]
    while stack:
        node, owner, head, stop, guard = stack.pop()
        if isinstance(node, (ast.stmt, ast.ExceptHandler)):
            a, b = _bounds(node)
            role = kind(node)
            if isinstance(node, DEFS):
                owner = (owner + "." + node.name if owner else node.name)[-128:]
                head, stop, guard = (a, b), node.end_lineno, None
            # A long string, signature or chained expression must not monopolize the packet.
            for start in range(a, b + 1, MAX_BLOCK_LINES):
                if len(records) >= MAX_UNITS:
                    return records, True
                end = min(b, start + MAX_BLOCK_LINES - 1)
                raw = "\n".join(lines[start-1:end])
                if not raw.strip():
                    continue
                names = frozenset(w.casefold() for w in WORD.findall(raw))
                calls = frozenset(w.casefold() for w in CALL.findall(raw))
                if role in ("class", "definition"):
                    calls = calls - {node.name.casefold()}
                label = "call" if calls and role == "statement" else role
                records.append(Unit(path, owner, head, stop, guard, start, end, label,
                                    frozenset(tokens(raw)) & intent.words, names, calls,
                                    any(q in raw for q in intent.quotes)))
            if isinstance(node, BLOCK):
                guard = (a, b)
        # No expression recursion. Statements in cases, exceptions and else branches survive.
        children = [c for c in ast.iter_child_nodes(node) if isinstance(
            c, (ast.stmt, ast.ExceptHandler, ast.match_case))]
        stack.extend((child, owner, head, stop, guard) for child in reversed(children))
    return records, False


def collect(index, hits, intent):
    units = []
    clipped = []
    for hit in hits[:5]:
        rows, truncated = statements(index, hit.path, intent)
        units.extend(rows)
        if truncated:
            clipped.append(hit.path)
    return units, tuple(clipped)
