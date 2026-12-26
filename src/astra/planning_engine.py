"""A bounded read-only planner that drives the existing sequential Agent loop."""
from __future__ import annotations

import json
import time
from dataclasses import replace
from .agent import Limits, run
from .evidence import Ledger, PlanningTools, ref_for
from .investigation import ReadTools, Script
from .plan_schema import CONTEXT, MAX_CALLS, READS, SECONDS
from .plan_validator import validate
from .plan_verifier import corroborate, proof, satisfied
from .protocol import AstraError, Completion, Message, ToolCall, Usage, encode, parse_object, require
from .replanner import revise
from .task_decomposer import decompose
from .task_scheduler import choose
from .task_understanding import matches, understand

MODES = ("fixed", "static", "adaptive")


def selected(cap):
    """Frozen after development. Four calls favor the original pipeline."""
    return "fixed" if cap == 4 else "adaptive"


LIMIT_ERRORS = {"time_limit", "call_limit", "context_limit", "step_limit",
                "attempt_limit", "revision_limit", "budget_exhausted", "output_limit"}


class Controller:
    """State belongs to one run. The controller issues one request per Agent turn."""
    def __init__(self, tools, goal, mode, cap, clock, advice=None):
        self.advice = advice
        self.tools, self.goal, self.mode, self.cap = tools, goal, mode, cap
        self.clock, self.deadline = clock, clock() + SECONDS
        self.book = Ledger(tools.catalog, tools.query)
        self.plan = validate(decompose(goal)) if mode != "fixed" else None
        self.state = {s.id: "PENDING" for s in self.plan.steps} if self.plan else {}
        self.used = len(self.state)
        self.ranks, self.options, self.alternatives = {}, {}, {}
        self.visited, self.events, self.changes = set(), [], []
        self.current = None
        self.query_log = []
        self.calls = self.peak = self.reused = self.discarded = 0
        self.result = "insufficient_evidence"
        self.fixed = Script()

    def guard(self):
        require(self.clock() < self.deadline, "time_limit")
        self.tools.engine.index.assert_same(self.tools.engine.index.files)

    def mark(self, step, state, reason=""):
        self.state[step.id] = state
        event = {"id": step.id, "state": state, "action": step.action, "attempt": step.attempt}
        if reason:
            event["reason"] = reason
        self.events.append(event)

    def replace(self, step, reason):
        self.mark(step, "FAILED", reason)
        if self.mode != "adaptive":
            raise AstraError(reason)
        narrow = reason == "output_limit"
        if narrow:
            require(step.action == "read_scope", "budget_exhausted")
            origin = step
        else:
            choices = [s for s in self.plan.steps if s.branch == step.branch
                       and s.hop <= step.hop and self.alternatives.get(s.id)]
            require(choices, "insufficient_evidence")
            origin = choices[-1]
            self.options[step.branch] = self.alternatives[origin.id]
        self.mark(origin, "REPLANNING", reason)
        updated, remap = revise(self.plan, origin, self.state, self.used, len(self.changes),
                                narrow=narrow)
        self.book.discard(remap)
        self.reused += len(self.book.records)
        self.discarded += len(remap)
        self.used += len(remap)
        self.changes.append({"reason": reason, "replaced": remap,
                             "retained": [e.id for e in self.book.records.values()]})
        for old, new in remap.items():
            self.state.pop(old)
            self.state[new] = "PENDING"
            self.alternatives.pop(old, None)
        self.plan = updated

    def order(self, ref):
        catalog = self.tools.catalog
        path = catalog.rows[ref][0]
        return (not satisfied(self.goal, ref, catalog), self.ranks.get(path, 6), ref)

    def accept(self, step, response):
        self.mark(step, "VERIFYING")
        if not response["ok"]:
            if response["error"] == "output_limit" and step.action in READS:
                return self.replace(step, "output_limit")
            raise AstraError(response["error"])
        data = response["data"]
        if step.action == "rank_files":
            require(data == json.loads(json.dumps(self.tools.rank())), "invalid_ranking")
            self.ranks = {hit["path"]: i for i, hit in enumerate(data["hits"])}
        elif step.action == "search_symbols":
            anchor = self.goal.anchors[step.branch]
            candidates = [ref_for(s["path"], s["name"]) for s in data["matches"]]
            catalog = self.tools.catalog
            selected = {r for r in candidates if r in catalog.rows and matches(r, anchor)}
            require(selected and (self.goal.traversal or len(selected) == 1), "insufficient_evidence")
            choices = sorted(selected, key=self.order)
            self.options[step.branch] = (self.advice.reorder(catalog, choices)
                                         if self.advice else choices)
        else:
            options = self.options[step.branch]
            ref = options[0]
            if step.action == "read_scope":
                require(data.pop("module", None) == self.tools.engine.index.files.get(data["path"]),
                        "invalid_module")
            require(data["ref"] == ref, "invalid_evidence")
            self.book.add(step.id, data)
            self.alternatives[step.id] = options[1:]
            self.options[step.branch] = []
            if self.goal.traversal and not proof(self.goal, self.book)[0]:
                seen = {e.source["ref"] for e in self.book.records.values()}
                neighbors = set(data["callers" if self.goal.reverse else "callees"]) - seen
                if self.goal.intent == "find_tests":
                    neighbors = {r for r in neighbors if
                                 self.tools.catalog.index.kinds[self.tools.catalog.rows[r][0]] == "test"}
                if not neighbors or step.hop == 3:
                    return self.replace(step, "insufficient_evidence")
                self.options[step.branch] = sorted(neighbors, key=self.order)
        self.mark(step, "COMPLETED")

    def advance(self, on_text):
        while True:
            self.guard()
            step = choose(self.plan, self.state)
            if (self.advice and step.action == "read_scope" and self.options.get(step.branch)
                    and self.calls < self.cap and self.advice.narrow(
                        self.tools.catalog, self.options[step.branch][0])):
                step = replace(step, action="read_symbol", objective="Verify a bounded definition")
                updated = tuple(step if s.id == step.id else s for s in self.plan.steps)
                self.plan = validate(replace(self.plan, steps=updated))
            self.current = step
            self.mark(step, "READY")
            if step.action in READS and step.hop and not self.options.get(step.branch):
                require(proof(self.goal, self.book)[0], "insufficient_evidence")
                self.mark(step, "SKIPPED", "endpoint_verified")
                continue
            self.mark(step, "RUNNING")
            if step.action == "verify":
                self.mark(step, "VERIFYING")
                chain, edges = proof(self.goal, self.book)
                require(chain, "insufficient_evidence")
                corroborate(self.goal, self.book, chain, edges)
                self.mark(step, "COMPLETED")
                self.result = "completed"
                self.current = None
                return Script.finish("completed", on_text)
            require(self.calls < self.cap, "budget_exhausted")
            args = {}
            if step.action == "search_symbols":
                args["name"] = self.goal.anchors[step.branch].split(":")[-1]
            elif step.action in READS:
                args["ref"] = self.options[step.branch][0]
            call = ToolCall(step.id, step.action, json.dumps(args))
            route = tuple(e.source["ref"] for e in self.book.records.values())
            signature = (call.name, call.arguments, route)
            if step.action in READS:
                require(signature not in self.visited, "no_progress")
            self.visited.add(signature)
            self.calls += 1
            return Completion(Message("assistant", calls=(call,)), "tool_calls", Usage(0, 1))

    def fixed_turn(self, request, on_text):
        # The unchanged 1.11 Script gets its original tools and four-call order.
        reply = self.fixed.stream(request, on_text)
        if reply.message.calls:
            require(self.calls < self.cap, "budget_exhausted")
            self.calls += 1
            name = reply.message.calls[0].name
            self.events.append({"id": f"F{self.calls}", "action": name, "state": "RUNNING"})
        elif self.calls == 4:
            response = parse_object(request.messages[-1].content)
            require(response["ok"], "insufficient_evidence")
            for row in response["data"]["evidence"]:
                path = row["path"]
                for span in row["snippets"]:
                    a, b = span["start"], span["end"]
                    require(span["text"] == self.tools.catalog.index.lines(path, a, b),
                            "invalid_evidence")
                    for sym in self.tools.catalog.index.symbols[path]:
                        if a <= sym.start and sym.end <= b:
                            ref = ref_for(path, sym.name)
                            self.book.add(f"F4.{self.book.serial+1}", self.tools.catalog.source(ref))
            if proof(self.goal, self.book)[0]:
                self.result = "completed"
        return reply

    def stream(self, request, on_text):
        self.guard()
        self.peak = max(self.peak, len(encode(request.wire(True))))
        if request.messages[-1].role == "tool":
            call = request.messages[-2].calls[0]
            value = request.messages[-1].content
            response = parse_object(value)
            self.query_log.append({"step": call.id, "action": call.name,
                                   "arguments": parse_object(call.arguments),
                                   "bytes": len(value.encode()),
                                   "status": "ok" if response["ok"] else response["error"]})
        if self.mode == "fixed":
            return self.fixed_turn(request, on_text)
        if self.current:
            last = request.messages[-1]
            require(last.tool_call_id == self.current.id, "invalid_step_result")
            self.accept(self.current, parse_object(last.content))
        return self.advance(on_text)


def execute(engine, query, mode="adaptive", cap=MAX_CALLS, *, clock=time.monotonic, advice=None):
    require(mode in MODES and type(cap) is int and 1 <= cap <= MAX_CALLS, "invalid_policy")
    goal = understand(query)
    report = {"policy": mode, "intent": goal.intent, "call_budget": cap, "files_written": [],
              "model_loaded": False, "status": "insufficient_evidence", "chain": [], "links": [],
              "evidence": [], "events": [], "changes": [], "calls": 0, "revisions": 0,
              "peak_request_bytes": 0, "evidence_bytes": 0, "reused": 0, "discarded": 0,
            "verified": False, "observations": []}
    if goal.intent in ("unknown", "unsafe"):
        if goal.intent == "unsafe":
            report["status"] = "unsafe_task"
        return report
    tools = PlanningTools(engine, query)
    registry = ReadTools(engine, query, tools.method, tools.budget) if mode == "fixed" else tools
    control = Controller(tools, goal, mode, cap, clock, advice if mode == "adaptive" else None)
    try:
        result = run(control, registry, query, Limits(steps=cap+1, calls=cap, errors=2,
                     context_bytes=CONTEXT, seconds=SECONDS), clock=clock)
        control.guard()
        require(control.calls == len(result.trace), "dispatch_mismatch")
        if control.result == "completed":
            chain, links = proof(goal, control.book)
            corroborate(goal, control.book, chain, links)
            report.update(status="completed", verified=True, chain=chain, links=links)
    except AstraError as error:
        code = error.code
        if code in LIMIT_ERRORS:
            code = "budget_exhausted"
        if code not in ("insufficient_evidence", "budget_exhausted", "snapshot_changed",
                        "no_progress", "permission_denied", "invalid_evidence"):
            raise
        report["status"] = code
        if control.current:
            control.mark(control.current, "BLOCKED", code)
        if code in ("snapshot_changed", "invalid_evidence"):
            control.book.records.clear()
    if control.plan:
        report["steps"] = [{**s, "status": control.state[s["id"]]}
                           for s in control.plan.wire()["steps"]]
    report.update(calls=control.calls, revisions=len(control.changes), reused=control.reused,
                  observations=control.query_log,
                  discarded=control.discarded, events=control.events, changes=control.changes,
                  evidence=control.book.export(), evidence_bytes=control.book.size(),
                  peak_request_bytes=control.peak)
    return report
