"""Replace a failed route without replaying the independent branches or resetting budgets."""
from dataclasses import replace
from .plan_schema import MAX_ATTEMPTS, MAX_REVISIONS, MAX_STEPS, READS
from .plan_validator import validate
from .protocol import require


def revise(plan, origin, state, used, revisions, *, narrow=False):
    require(revisions < MAX_REVISIONS, "revision_limit")
    require(origin.action in READS and origin.attempt < MAX_ATTEMPTS, "attempt_limit")
    # Descendants that consumed a superseded result also need fresh IDs.
    changed = {origin.id}
    while True:
        affected = {s.id for s in plan.steps if set(s.depends_on) & changed
                    and state[s.id] != "PENDING"}
        if affected <= changed:
            break
        changed.update(affected)
    require(used + len(changed) <= MAX_STEPS, "step_limit")
    remap = {key: f"T{used+i:02}" for i, key in enumerate(sorted(changed), 1)}
    steps = []
    for s in plan.steps:
        item = replace(s, depends_on=tuple(remap.get(k, k) for k in s.depends_on))
        if s.id in changed:
            item = replace(item, id=remap[s.id], attempt=s.attempt+1)
        if s.id == origin.id and narrow:
            item = replace(item, action="read_symbol", objective="Read only the target definition")
        steps.append(item)
    return validate(replace(plan, steps=tuple(steps))), remap
