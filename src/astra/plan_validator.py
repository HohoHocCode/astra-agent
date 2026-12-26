"""Reject malformed graphs, illegal permissions and infeasible execution contracts."""
import re
from .plan_schema import CONTRACTS, MAX_ATTEMPTS, MAX_STEPS, READS, VERSION
from .protocol import require
from .task_understanding import FORMS


def validate(plan):
    require(plan.version == VERSION and plan.permissions == ("read_only",), "invalid_contract")
    goal = plan.goal
    require(goal.intent in FORMS and len(goal.anchors) == (
        2 if goal.compare or (goal.traversal and goal.intent != "find_tests") else 1), "invalid_goal")
    require(0 < len(plan.steps) <= MAX_STEPS, "step_limit")
    table = {s.id: s for s in plan.steps}
    require(len(table) == len(plan.steps), "duplicate_step")
    for s in plan.steps:
        require(re.fullmatch(r"T[0-9]{2}", s.id) and s.objective.strip(), "invalid_step")
        require(s.action in CONTRACTS, "permission_denied")
        require(s.required_evidence == CONTRACTS[s.action], "missing_evidence_contract")
        require(1 <= s.attempt <= MAX_ATTEMPTS, "attempt_limit")
        require(set(s.depends_on) <= table.keys() and
                len(set(s.depends_on)) == len(s.depends_on), "invalid_dependency")
    seen = set()
    while len(seen) < len(table):
        ready = {k for k, s in table.items() if set(s.depends_on) <= seen} - seen
        require(ready, "plan_cycle")
        seen.update(ready)
    ends = [s for s in plan.steps if s.action == "verify"]
    require(len(ends) == 1, "missing_verification")
    active, queue = set(), [ends[0].id]
    while queue:
        key = queue.pop()
        if key not in active:
            active.add(key)
            queue.extend(table[key].depends_on)
    require(active == table.keys(), "orphan_step")
    require(sum(s.action == "rank_files" for s in plan.steps) == 1, "invalid_root")
    branches = set(range(2 if goal.compare else 1))
    require(len(ends[0].depends_on) == len(branches)
            and {table[d].branch for d in ends[0].depends_on} == branches, "invalid_join")
    for s in plan.steps:
        if s.action == "verify":
            require(all(table[k].action in READS for k in s.depends_on), "invalid_join")
        elif s.action == "rank_files":
            require(not s.depends_on, "invalid_root")
        else:
            require(len(s.depends_on) == 1 and s.branch in branches, "invalid_dependency")
            parent = table[s.depends_on[0]]
            if s.action == "search_symbols":
                require(parent.action == "rank_files", "invalid_lookup")
            elif s.hop == 0:
                require(parent.action == "search_symbols" and parent.branch == s.branch, "invalid_read")
            else:
                require(parent.action in READS and s.branch == parent.branch and
                        s.hop == parent.hop+1 and goal.traversal, "invalid_hop")
    return plan
