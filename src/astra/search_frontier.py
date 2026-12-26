"""Describe known alternatives along the current branch using live reads only."""
import json

from .plan_schema import MAX_REVISIONS, MAX_STEPS
from .recovery_feasibility import lockout, simulate
from .task_understanding import matches


def inspect(control, step):
    steps = [s for s in control.plan.steps if s.branch == step.branch
             and s.hop <= step.hop and control.alternatives.get(s.id)]
    live = control.book.records
    available = control.cap - control.calls
    used, revisions = control.used, len(control.changes)
    points = []
    for origin in steps:
        options = control.alternatives[origin.id]
        ref = options[0]
        terminal = origin.hop > 0 and matches(ref, control.goal.anchors[-1])
        prefix = tuple(e.source["ref"] for sid, e in live.items()
                       if control.state.get(sid) and sid in {
                           s.id for s in control.plan.steps
                           if s.branch != origin.branch or s.hop < origin.hop})
        signature = (origin.action, json.dumps({"ref": ref}), prefix)
        cost = simulate(control.plan, control.state, origin, used, revisions, available,
                        1 if terminal else 2, list(live), repeated=signature in control.visited)
        points.append(dict(step=origin.id, hop=origin.hop, attempt=origin.attempt,
                           next=ref, alternatives=list(options), terminal=terminal, **cost))
    risk = None
    if len(steps) > 1 and points[0]["feasible"]:
        risk = lockout(control.plan, control.state, steps[-1], steps[0], used,
                       revisions, available, points[0]["min_reads"])
    return dict(failed_step=step.id, failed_hop=step.hop, remaining_calls=available,
                remaining_steps=MAX_STEPS-used, remaining_revisions=MAX_REVISIONS-revisions,
                points=points, lockout=risk, no_feasible_route=not any(p["feasible"] for p in points))


def eligible(goal, frontier):
    points = frontier["points"]
    return bool(goal.intent == "trace_execution" and len(goal.anchors) == 2
                and len(points) >= 2 and frontier["lockout"] and points[0]["feasible"]
                and not points[-1]["terminal"] and frontier["remaining_calls"] >= 2)
