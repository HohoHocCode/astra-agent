"""Pick exactly one ready step. Completed guards can skip unused traversal slots."""
from .protocol import require

COST = {"rank_files": 1, "search_symbols": 2, "read_symbol": 3, "read_scope": 4, "verify": 0}


def choose(plan, state):
    ready = [s for s in plan.steps if state[s.id] == "PENDING" and
             all(state[k] in ("COMPLETED", "SKIPPED") for k in s.depends_on)]
    require(ready, "no_progress")

    def priority(s):
        unlocks = sum(s.id in n.depends_on for n in plan.steps)
        return (-unlocks, s.action != "search_symbols", COST[s.action], s.id)
    return min(ready, key=priority)
