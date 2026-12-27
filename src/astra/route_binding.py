"""Optional binding of a fixture answer after validated read-only agent batches."""
from __future__ import annotations

import re

from .agent import Limits, Run, drive
from .protocol import AstraError, require
from .route_search import decode_leaf


def resolve(problem, graph, opened):
    """No access to unopened leaf values, hints, prior answers or the scorer."""
    pending = [()]
    complete = True
    while pending:
        pos = pending.pop()
        path = graph.paths[pos]
        if path not in opened:
            complete = False
            continue
        if graph.children[pos]:
            pending.extend(reversed(graph.children[pos]))
        else:
            value = decode_leaf(problem.files[path], problem.zone, path)
            if value:
                return value
    return "NONE" if complete else None


def bind(problem, model, registry, stops):
    """Pause only between complete batches. Trusted in-memory replay preserves accounting."""
    require(not registry.mutable, "mutable_checkpoint")
    cap = problem.calls
    limits = Limits(steps=cap + 1, calls=cap, repeats=2, generated_tokens=768, seconds=1200)
    previous = None
    info = dict(bound=False)
    answer = ""
    try:
        for step in range(1, limits.steps + 1):
            pause = step if step < limits.steps else None
            result = drive(model, registry, problem.task, limits, pause_after=pause,
                           restored=previous)
            if isinstance(result, Run):
                answer = result.answer
                break
            certificate = resolve(problem, registry.graph, set(registry.seen))
            if certificate is not None:
                info["bound"] = True
                answer = certificate
                break
            previous = result
    except AstraError as exc:
        if exc.code not in stops:
            raise
        info["stop"] = exc.code
    return answer, registry.seen, dict(**info, invalid=registry.invalid, reads=len(registry.seen))


def diagnostic(answer, target):
    """Post-score categories only. No credit or feedback for an approximate answer."""
    body = answer.strip()
    syntax = bool(re.fullmatch(r"NONE|K[0-9]{7} src/m[0-9]{3}\.py:[1-9][0-9]*", body))
    value, _, citation = target.partition(" ")
    return dict(syntax=syntax, contains_value=value in body,
                contains_citation=citation in body if citation else None,
                extra_text=target in body and body != target)
