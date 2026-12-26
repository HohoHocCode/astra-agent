"""Registered alternatives on the candidate copy. At most one two-edge probe."""
from .protocol import require
from .search_frontier import eligible
from .task_understanding import matches


def choose(arm, goal, frontier, catalog, probed):
    require(arm in ("shallow", "budget", "index", "r01"), "invalid_recovery_arm")
    points = frontier["points"]
    decision = dict(chosen=points[-1]["step"] if points else None, checks=0, edges=None,
                    strategy="adaptive")
    if len(points) < 2 or goal.intent != "trace_execution" or frontier["remaining_calls"] < 1:
        return decision
    if arm == "shallow":
        first = next((p for p in points if p["feasible"]), None)
        if first:
            decision.update(chosen=first["step"], strategy="earliest_feasible")
        return decision
    if not eligible(goal, frontier):
        return decision
    if arm == "budget":
        decision.update(chosen=points[0]["step"], strategy="avoid_lockout")
        return decision
    if probed:
        return decision
    targets = [ref for ref in catalog.rows if matches(ref, goal.anchors[-1])]
    decision["scanned"] = len(catalog.rows)
    if len(targets) != 1:
        return decision
    edges = [(point["next"], targets[0]) in catalog.edges for point in (points[0], points[-1])]
    decision.update(checks=2, edges=edges)
    if arm == "r01" and edges == [True, False]:
        decision.update(chosen=points[0]["step"], strategy="direct_escape")
    return decision
