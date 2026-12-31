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
SCOPES = frozenset(DEFS)
GUARDS = frozenset(BLOCK)
COMPOSITE = SCOPES | GUARDS
LOOPS_AND_IF = (ast.If, ast.While, ast.For, ast.AsyncFor)
ROLES = {
    **dict.fromkeys(BLOCK, "condition"),
    **dict.fromkeys((ast.Try, ast.TryStar, ast.ExceptHandler, ast.Raise), "error"),
    **dict.fromkeys((ast.Import, ast.ImportFrom), "import"),
    **dict.fromkeys((ast.Assign, ast.AnnAssign, ast.AugAssign), "assign"),
    ast.FunctionDef: "definition", ast.AsyncFunctionDef: "definition", ast.ClassDef: "class",
    ast.Assert: "assert", ast.Return: "return",
}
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
    if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
        return "doc"
    return ROLES.get(type(node), "statement")


def _children(node):
    """Statement lists in AST field order, without walking expressions or arguments."""
    if isinstance(node, ast.Match):
        return node.cases
    if isinstance(node, (ast.Try, ast.TryStar)):
        return node.body + node.handlers + node.orelse + node.finalbody
    if isinstance(node, LOOPS_AND_IF):
        return node.body + node.orelse
    return node.body


def _bounds(node):
    a, b = node.lineno, node.end_lineno
    if type(node) in SCOPES and node.decorator_list:
        a = node.decorator_list[0].lineno
    if type(node) in COMPOSITE:
        first = node.cases[0].pattern if isinstance(node, ast.Match) else node.body[0]
        # A decorator belongs to the child, even when it is the first class member.
        decorators = getattr(first, "decorator_list", ())
        first_line = decorators[0].lineno if decorators else first.lineno
        b = max(node.lineno, first_line - 1)
        if isinstance(node, ast.ExceptHandler) and node.type:
            b = max(b, node.type.end_lineno)
    return a, b


def _needles(intent):
    """Necessary substrings only. The tokenizer can reduce a terminal 'ies' to 'y'."""
    words = {w[:-1] if w.endswith("y") and len(w) >= 3 else w for w in intent.words}
    return tuple(sorted(words | intent.identifiers | {q.casefold() for q in intent.quotes}))


def _forms(words):
    # All possible raw spellings of a term after the analyzer's terminal s/ies rules.
    possible = set(words)
    for w in words:
        if len(w) >= 3:
            possible.add(w + "s")
            if w.endswith("y"):
                possible.add(w[:-1] + "ies")
    return {s: w for s in possible for w in tokens(s) if w in words}


_CAMEL = re.compile(r"(?<=[a-z])(?=[A-Z])")
_TERMS = re.compile(r"[^\W_]+")


def _overlap(raw, forms):
    text = _CAMEL.sub(" ", raw).casefold()
    return frozenset(forms[w] for w in _TERMS.findall(text) if w in forms)


def statements(index, path, intent, *, sparse=False, edge_lines=(), targets=(), skipped=None,
               forms=None):
    """One bounded pass per file. A truncated scan is observable in the result."""
    require(path in index.symbols, "path_not_available")
    body = index.files[path]
    try:
        tree = ast.parse(body)
    except (SyntaxError, ValueError, RecursionError):
        raise AstraError("invalid_syntax") from None
    lines = body.split("\n")
    records, count = [], 0
    keys = _needles(intent) if sparse else ()
    if forms is None:
        forms = _forms(intent.words)
    stack = [(tree, "", None, len(lines), None)]
    while stack:
        node, owner, head, stop, guard = stack.pop()
        cls = type(node)
        if cls not in (ast.Module, ast.match_case):
            a, b = _bounds(node)
            role = kind(node)
            if cls in SCOPES:
                owner = (owner + "." + node.name if owner else node.name)[-128:]
                head, stop, guard = (a, b), node.end_lineno, None
            # A long string, signature or chained expression must not monopolize the packet.
            for start in range(a, b + 1, MAX_BLOCK_LINES):
                if count >= MAX_UNITS:
                    return records, True
                end = min(b, start + MAX_BLOCK_LINES - 1)
                raw = lines[start-1] if start == end else "\n".join(lines[start-1:end])
                if not raw.strip():
                    continue
                count += 1
                if sparse:
                    # Keep both ends of resolved calls, including aliases with no lexical hit.
                    text = raw.casefold()
                    if not any(w in text for w in keys):
                        possible = edge_lines and any(n in edge_lines for n in range(start, end + 1))
                        if not possible and not (targets and cls in SCOPES
                                                and node.name.casefold() in targets):
                            if skipped is not None:
                                skipped[path] = skipped.get(path, 0) + 1
                            continue
                names = frozenset(map(str.casefold, WORD.findall(raw)))
                calls = frozenset(map(str.casefold, CALL.findall(raw))) if "(" in raw else frozenset()
                if role in ("class", "definition"):
                    calls = calls - {node.name.casefold()}
                label = "call" if calls and role == "statement" else role
                records.append(Unit(path, owner, head, stop, guard, start, end, label,
                                    _overlap(raw, forms), names, calls,
                                    any(q in raw for q in intent.quotes)))
            if cls in GUARDS:
                guard = (a, b)
            elif cls not in SCOPES:
                continue
        for child in reversed(_children(node)):
            stack.append((child, owner, head, stop, guard))
    return records, False


def collect(index, hits, intent, *, sparse=False, graph=None, skipped=None):
    units = []
    clipped = []
    edges = {h.path: set() for h in hits[:5]}
    targets = {p: set() for p in edges}
    forms = _forms(intent.words)
    if graph is not None and sparse:
        for p in edges:
            for dest, symbol, line in graph.callees[p]:
                if dest in targets:
                    edges[p].add(line)
                    targets[dest].add(symbol.casefold())
    for hit in hits[:5]:
        rows, truncated = statements(index, hit.path, intent, sparse=sparse,
                                     edge_lines=edges[hit.path], targets=targets[hit.path],
                                     skipped=skipped, forms=forms)
        units.extend(rows)
        if truncated:
            clipped.append(hit.path)
    return units, tuple(clipped)
