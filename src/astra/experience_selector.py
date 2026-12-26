"""Delay route recall until the live symbol search actually returns a choice."""
from time import perf_counter

from .memory_retrieval import Advice, preflight


class Selector:
    """One per Adaptive investigation. The callback can only return exact routes."""

    def __init__(self, goal, cap, policy, recall):
        self.recall = recall
        self.enabled = goal.traversal and cap >= 4
        self.reason = ("not_traversal" if not goal.traversal else
                       "budget_too_small" if cap < 4 else "no_choice")
        self.route = Advice()
        self.size = preflight() if policy == "hybrid" else None
        self.state = "SKIPPED"
        self.checked = self.size_checked = False
        self.read_ms = 0.0
        self.candidates = 0

    @property
    def applied(self):
        # A size preflight has no persisted strategy ID or usage record.
        return self.route.applied

    def reorder(self, catalog, choices):
        self.candidates = len(choices)
        if not self.enabled or self.checked:
            return choices
        if len(choices) < 2:
            self.reason = "single_candidate"
            return choices
        self.checked = True
        self.reason = "ambiguous_candidates"
        start = perf_counter()
        self.route, self.state = self.recall()
        self.read_ms = (perf_counter()-start)*1000
        return self.route.reorder(catalog, choices)

    def narrow(self, catalog, ref):
        if self.size is None:
            return False
        self.size_checked = True
        return self.size.narrow(catalog, ref)

    def summary(self):
        return {**self.route.summary(), "memory_checked": self.checked,
                "memory_applied": bool(self.applied), "reason": self.reason,
                "candidate_count": self.candidates, "candidate_reordered": bool(self.applied),
                "stateless_size_check": self.size_checked,
                "size_applied": bool(self.size and self.size.applied)}
