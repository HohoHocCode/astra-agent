"""Model a reroute on immutable plans. No read tools, graph or oracle here."""
from .plan_schema import MAX_STEPS
from .protocol import AstraError
from .replanner import revise

_LIMITS = ("revision_limit", "attempt_limit", "step_limit")


def simulate(plan, state, step, used, revisions, available, minimum, live, *, repeated=False):
    """Return a lower bound, never a promise that a path will work."""
    result = dict(min_reads=minimum, replaced=[], retained=list(live), invalidated=[],
                  remaining_steps=MAX_STEPS-used, feasible=False, blocker=None)
    try:
        _, remap = revise(plan, step, state, used, revisions)
    except AstraError as exc:
        if exc.code not in _LIMITS:
            raise
        result["blocker"] = exc.code.upper()
        return result
    result.update(replaced=list(remap), remaining_steps=MAX_STEPS-used-len(remap),
                  retained=[s for s in live if s not in remap],
                  invalidated=[s for s in live if s in remap])
    reason = ("NO_PROGRESS" if repeated else "CALL_LIMIT" if available < minimum else
              "DEPTH_LIMIT" if step.hop + minimum > 4 else None)
    result.update(blocker=reason, feasible=reason is None)
    return result


def lockout(plan, state, deeper, earlier, used, revisions, available, minimum):
    """Could the earlier point still be retried after one failed deeper read?"""
    try:
        projected, remap = revise(plan, deeper, state, used, revisions)
        future = {remap.get(k, k): ("PENDING" if k in remap else v) for k, v in state.items()}
        future[remap[deeper.id]] = "FAILED"
        revise(projected, earlier, future, used+len(remap), revisions+1)
    except AstraError as exc:
        if exc.code not in _LIMITS:
            raise
        return exc.code.upper()
    return "CALL_LIMIT" if available-1 < minimum else None
