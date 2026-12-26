"""Fit exact source spans and provenance inside a compact UTF-8 JSON envelope."""
import json
from .protocol import require
from .task_analyzer import analyze, tokens

BUDGETS = {"micro": 8192, "compact": 16384, "standard": 32768}


def byte_count(value):
    return len(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode())


def _merge(index, path, spans, reasons):
    merged = []
    for start, end in sorted(spans):
        if merged and start <= merged[-1][1] + 1:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return {"path": path, "reasons": list(reasons),
            "snippets": [{"start": a, "end": b, "text": index.lines(path, a, b)}
                         for a, b in merged]}


def _spans(index, path, terms):
    rows = []
    lines = index.files[path].split("\n")
    for sym in index.symbols[path]:
        names = set(tokens(sym.name))
        score = len(names & terms) * 3
        if score == 0:
            score = len(set(tokens("\n".join(lines[sym.start-1:sym.end]))) & terms)
        rows.append((-score, sym.start, sym.end, sym))
    for pos, (negative, start, end, sym) in enumerate(sorted(rows, key=lambda row: row[:3])):
        if pos and (not negative or pos >= 3):
            break
        ranges = [(start, end)]
        if sym.kind == "method":
            ranges += [(s.start, s.start) for s in index.symbols[path]
                       if s.kind == "class" and s.start <= start <= s.end]
        yield ranges
    if not rows:
        yield [(1, min(20, len(lines)))]


def build(index, query, ranked, profile):
    require(profile in BUDGETS, "unknown_budget")
    terms, limit = analyze(query), BUDGETS[profile]
    chosen, entries, omitted = {}, {}, []
    hits = ranked[:5]
    options = {}
    for h in hits:
        require(h.path in index.symbols, "path_not_available")
        options[h.path] = list(_spans(index, h.path, terms))
    # Offer one primary definition from each file before secondary definitions.
    for turn in range(3):
        for hit in hits:
            path = hit.path
            if turn >= len(options[path]):
                continue
            proposal = options[path][turn]
            old = chosen.get(path, [])
            for extra in (index.imports[path], ()):
                spans = old + proposal + list(extra)
                item = _merge(index, path, spans, hit.reasons)
                candidate = {**entries, path: item}
                if byte_count(list(candidate.values())) <= limit:
                    entries, chosen = candidate, {**chosen, path: spans}
                    break
            else:
                omitted.append({"path": path, "start": proposal[0][0], "end": proposal[0][1]})
    data = list(entries.values())
    return {"profile": profile, "limit": limit, "bytes": byte_count(data), "evidence": data,
            "omitted": omitted, "status": "partial" if omitted else ("ready" if data else "no_match")}
