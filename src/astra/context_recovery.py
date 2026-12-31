"""Evidence recovery limited to the registered Python snapshot and five ranked files."""
import ast
from dataclasses import replace
import re

from .context_intent import interpret
from .relevance import Hit
from .repository_index import module_name

_FILE = re.compile(r"(?<![\w./\\:-])(?:[A-Za-z_]\w*/)*[A-Za-z_]\w*\.py(?![\w/\\-]|\.\w)", re.ASCII)


def _exports(index, path, attr):
    """Require an actual top-level import binding, including parenthesized aliases."""
    for node in ast.parse(index.files[path]).body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if any((alias.asname or alias.name.split(".")[0]) == attr for alias in node.names):
                return True
    return False


def named_path(index, query):
    """Resolve one explicit Python path or quoted module within this snapshot only."""
    quotes = interpret(query).quotes
    mentions = set(_FILE.findall(query))
    mentions.update(q for q in quotes if re.fullmatch(r"[A-Za-z_]\w*(?:\.\w+)*", q, re.ASCII))
    found = set()
    for name in sorted(mentions):
        if name.endswith(".py"):
            paths = {p for p in index.symbols if p == name or p.endswith("/" + name)}
        else:
            paths = {p for p in index.symbols if module_name(p) == name or
                     module_name(p).endswith("." + name)}
        if len(paths) > 1:
            # A second *verbatim* quoted string can distinguish identically named modules.
            # Different corroborating files still make the selection ambiguous.
            paths = {p for p in paths if any(q != name and len(q) >= 4 and q in index.files[p]
                                               for q in quotes)}
            if len(paths) != 1:
                return None
        found.update(paths)
    # An explicit package.member can point to an otherwise invisible re-export.
    dotted = re.findall(r"(?<![\w.])([A-Za-z_]\w*(?:\.\w+)*)\.(\w+)\b", query, re.ASCII)
    for mod, attr in sorted(set(dotted)):
        path = index.modules.get(mod)
        if path and _exports(index, path, attr):
            found.add(path)
    return next(iter(found)) if len(found) == 1 else None


def recover_ranking(index, query, original, recover):
    hits = original.hits[:5]
    path = named_path(index, query) if recover else None
    if not path or any(h.path == path for h in hits):
        return original, None
    hit = Hit(path, 0, ("explicit_name",))
    return replace(original, hits=(*hits[:4], hit)), path


def support(index, graph, selected, scored, query, paths):
    """A single hop from the initial evidence. No transitive expansion on new rows."""
    intent = interpret(query)
    init = re.search(r"\b(?:constructors?|__init__|khởi tạo)\b", query, re.I)
    for item in scored:
        u = item.unit
        if (u.role in ("assign", "import") and u.names & intent.exact or
                init and "__init__" in u.names and u.role in ("call", "definition")):
            if u.head and u.head[1] - u.head[0] < 4 and u.role == "call":
                yield u.path, *u.head
            yield u.path, u.start, u.end
    for path in paths:
        numbers = sorted(selected.get(path, ()))
        if not numbers or index.kinds[path] != "source":
            continue
        # Retain short missing branches between excerpts of the same function.
        for left, right in zip(numbers, numbers[1:]):
            if 2 <= right - left <= 11 and any(
                    s.start <= left and right <= s.end and s.kind != "class"
                    for s in index.symbols[path]):
                yield path, left + 1, right - 1
    for path in paths:
        if path not in selected:
            continue
        for dest, name, line in sorted(graph.callees[path]):
            if dest not in paths or dest == path or line not in selected[path]:
                continue
            if index.kinds[path] == "source":
                for a, b in index.imports[path]:
                    if name in index.lines(path, a, b):
                        yield path, a, b
            for symbol in index.symbols[dest]:
                if symbol.name != name:
                    continue
                length = symbol.end - symbol.start + 1
                if (length <= 8 or symbol.kind == "class" and length <= 24
                        and any(symbol.start <= n <= symbol.end for n in selected.get(dest, ()))):
                    yield dest, symbol.start, symbol.end
