"""Objective checks over surviving definitions. Grader labels are not available."""
from collections import deque
from .protocol import require
from .task_understanding import matches


def satisfied(goal, ref, catalog):
    if goal.intent == "find_tests":
        path, sym = catalog.rows[ref]
        return (catalog.index.kinds[path] == "test" and sym.kind == "function"
                and sym.name.startswith("test_"))
    return matches(ref, goal.anchors[-1])


def proof(goal, ledger):
    """Only verified definitions in this ledger may become chain vertices."""
    evidence = ledger.export()
    catalog = ledger.catalog
    refs = sorted({r["ref"] for r in evidence})
    starts = [r for r in refs if matches(r, goal.anchors[0])]
    if not goal.traversal:
        selected = []
        for anchor in goal.anchors:
            choices = [r for r in refs if matches(r, anchor)]
            if len(choices) != 1 or choices[0] in selected:
                return [], []
            if sum(matches(r, anchor) for r in catalog.rows) != 1:
                return [], []
            selected += choices
        return selected, []

    edges = catalog.backward if goal.reverse else catalog.forward
    queue = deque([[s] for s in starts])
    while queue:
        path = queue.popleft()
        end = path[-1]
        if len(path) > 1 and satisfied(goal, end, catalog):
            links = [catalog.link(b, a) if goal.reverse else catalog.link(a, b)
                     for a, b in zip(path, path[1:])]
            return path, links
        if len(path) < 4:
            for dest in sorted(edges[end].intersection(refs) - set(path)):
                queue.append([*path, dest])
    return [], []


def corroborate(goal, ledger, chain, links):
    expected, edges = proof(goal, ledger)
    require(chain and expected == chain and links == edges, "unverified_objective")
    for link in links:
        name = link["caller"]
        item = next(e.source for e in ledger.records.values() if e.source["ref"] == name)
        require(item["path"] == link["path"] and item["start"] <= link["line"] <= item["end"],
                "unverified_caller")
    return True
