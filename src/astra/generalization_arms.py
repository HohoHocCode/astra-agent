"""Single-edge controls. The two-edge candidate stays in the pinned X01 adapter."""
from time import perf_counter

from .experience_selector import Selector
from .protocol import require
from .task_understanding import matches


def suppress(arm, edge):
    require(arm in ("original_only", "hint_only") and type(edge) is bool, "invalid_ablation")
    return edge if arm == "original_only" else not edge


class SingleEdge(Selector):
    def __init__(self, goal, cap, recall, arm):
        super().__init__(goal, cap, "hybrid", recall)
        self.goal, self.cap, self.arm = goal, cap, arm
        self.lookups = self.scan = 0
        self.signal_ms = 0.0

    def reorder(self, catalog, choices):
        proposed = super().reorder(catalog, choices)
        if (not self.applied or self.cap != 4 or len(choices) != 2
                or self.goal.intent != "trace_execution" or len(self.goal.anchors) != 2):
            return proposed
        start = perf_counter()
        self.scan = len(catalog.rows)
        goals = [ref for ref in catalog.rows if matches(ref, self.goal.anchors[1])]
        if len(goals) == 1:
            ref = choices[0] if self.arm == "original_only" else proposed[0]
            self.lookups = 1
            if suppress(self.arm, (ref, goals[0]) in catalog.edges):
                self.route.applied.clear()
                proposed = choices
        self.signal_ms = (perf_counter()-start)*1000
        return proposed
