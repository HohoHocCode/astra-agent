"""Construct a bounded DAG of lookup, conditional traversal and verification steps."""
from .plan_schema import CONTRACTS, Plan, Step
from .protocol import require
from .task_understanding import FORMS


def decompose(goal):
    require(goal.intent in FORMS, "unsupported_goal")
    steps = []

    def add(action, description, needs=(), branch=0, hop=0):
        tag = f"T{len(steps)+1:02}"
        steps.append(Step(tag, description, action, tuple(needs), CONTRACTS[action], branch, hop))
        return tag

    start = add("rank_files", "Rank candidate paths for this request")
    ends = []
    for branch in range(2 if goal.compare else 1):
        prior = add("search_symbols", "Resolve " + goal.anchors[branch], (start,), branch)
        # Reserve conditional reads. A verified endpoint skips the remaining hops.
        depth = 4 if goal.traversal else 1
        for hop in range(depth):
            description = ("Inspect a direct caller" if goal.reverse else "Inspect a direct callee")
            prior = add("read_scope", description if hop else "Read the selected definition",
                        (prior,), branch, hop)
        ends.append(prior)
    add("verify", "Check source spans and requested relationships", ends)
    return Plan(goal, tuple(steps))
