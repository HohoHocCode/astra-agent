"""Isolated instrumentation for cold adaptive runs. Never imported by the planner."""
from time import monotonic, perf_counter

from .agent import Limits, run
from .evidence import PlanningTools
from .plan_schema import CONTEXT, SECONDS
from .plan_verifier import corroborate, proof
from .planning_engine import Controller, LIMIT_ERRORS, execute
from .protocol import AstraError, encode, require
from .search_frontier import eligible, inspect
from .task_understanding import understand


class Instrumented(Controller):
    def __init__(self, tools, goal, cap, arm):
        super().__init__(tools, goal, "adaptive", cap, monotonic)
        self.arm, self.decisions, self.probed = arm, [], False
        self.context_bytes = 0

    def stream(self, request, on_text):
        self.context_bytes += len(encode(request.wire(True)))
        return super().stream(request, on_text)

    def replace(self, step, reason):
        if reason != "insufficient_evidence":
            return super().replace(step, reason)
        start = perf_counter()
        view = inspect(self, step)
        points = view["points"]
        last = points[-1]["step"] if points else None
        if self.arm == "adaptive":
            choice = dict(chosen=last, strategy="adaptive", checks=0, edges=None)
        else:
            from .recovery_strategies import choose
            choice = choose(self.arm, self.goal, view, self.tools.catalog, self.probed)
            self.probed |= "scanned" in choice
        chosen = choice["chosen"]
        point = next((p for p in points if p["step"] == chosen), None)
        changed = chosen != last
        require(not changed or (point and point["feasible"]), "impossible_reroute")
        depth = step.hop - point["hop"] if point else None
        record = dict(view, **choice, reason=reason, eligible=eligible(self.goal, view),
                      default=last, changed=changed, depth=depth, revised=False,
                      decision_ms=(perf_counter()-start)*1000)
        self.decisions.append(record)
        # Let the original replanner consume every attempt and invalidate descendants.
        hidden = {p["step"]: self.alternatives.pop(p["step"]) for p in points
                  if changed and p["hop"] > point["hop"]}
        try:
            super().replace(step, reason)
        except BaseException:
            self.alternatives.update(hidden)
            raise
        record["revised"] = True
        require(point and point["replaced"] == list(self.changes[-1]["replaced"])
                and set(point["retained"]) == set(self.book.records), "simulation_mismatch")


def investigate(engine, query, cap, arm):
    """Mirror the original driver to capture errors before public normalization."""
    goal = understand(query)
    if goal.intent in ("unsafe", "unknown"):
        report = execute(engine, query, "adaptive", cap)
        return report, report["status"], [], 0
    tools = PlanningTools(engine, query)
    ctrl = Instrumented(tools, goal, cap, arm)
    report = dict(policy="adaptive", intent=goal.intent, call_budget=cap, files_written=[],
                  model_loaded=False, status="insufficient_evidence", chain=[], links=[],
                  verified=False)
    raw = "insufficient_evidence"
    try:
        result = run(ctrl, tools, query, Limits(steps=cap+1, calls=cap, errors=2,
                     context_bytes=CONTEXT, seconds=SECONDS), clock=monotonic)
        ctrl.guard()
        require(ctrl.calls == len(result.trace), "dispatch_mismatch")
        if ctrl.result == "completed":
            chain, links = proof(goal, ctrl.book)
            corroborate(goal, ctrl.book, chain, links)
            report.update(status="completed", verified=True, chain=chain, links=links)
            raw = None
    except AstraError as exc:
        raw = exc.code
        code = "budget_exhausted" if raw in LIMIT_ERRORS else raw
        if code not in ("insufficient_evidence", "budget_exhausted", "no_progress"):
            raise
        report["status"] = code
        if ctrl.current:
            ctrl.mark(ctrl.current, "BLOCKED", code)
    report["steps"] = [{**s, "status": ctrl.state[s["id"]]} for s in ctrl.plan.wire()["steps"]]
    report.update(calls=ctrl.calls, revisions=len(ctrl.changes), reused=ctrl.reused,
                  observations=ctrl.query_log, discarded=ctrl.discarded, events=ctrl.events,
                  changes=ctrl.changes, evidence=ctrl.book.export(), evidence_bytes=ctrl.book.size(),
                  peak_request_bytes=ctrl.peak)
    return report, raw, ctrl.decisions, ctrl.context_bytes
