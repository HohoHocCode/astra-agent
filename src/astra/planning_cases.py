"""CPU smoke checks for plan construction, execution boundaries and recovery."""
from dataclasses import replace

from .evidence import Catalog, Ledger
from .plan_validator import validate
from .planning_engine import execute
from .planning_fixture import inputs, task
from .protocol import AstraError, require
from .relevance import Search
from .repository_index import RepositoryIndex
from .task_decomposer import decompose
from .task_scheduler import choose
from .task_understanding import understand

TASKS = tuple(f"S{i}" for i in range(76, 101))


def rejection(code, function):
    try:
        function()
    except AstraError as exc:
        require(exc.code == code, "unexpected_error")
        return code
    raise AstraError("missing_refusal")


def check_graph(n):
    goal = understand(task("P03")[1])
    plan = validate(decompose(goal))
    if n in (76, 77, 78):
        result = understand({76: task("P01")[1], 77: task("P04")[1], 78: "Fix it."}[n])
        require(result.intent == {76: "locate_symbol", 77: "trace_bug", 78: "unknown"}[n],
                "unexpected_intent")
        return result.intent
    if n == 79:
        require(len(plan.steps) == 7 and plan.steps[-1].action == "verify", "bad_decomposition")
        return "conditional_chain"
    if n == 80:
        branch = validate(decompose(understand(task("P09")[1])))
        require(len(branch.steps[-1].depends_on) == 2, "missing_join")
        return "parallel_dependencies"
    if n == 81:
        require(plan.wire() == decompose(goal).wire(), "unstable_plan")
        return "stable_plan"
    if n in (82, 83, 84):
        steps = list(plan.steps)
        if n == 83:
            steps.append(steps[0])
        else:
            steps[0] = replace(steps[0], depends_on=(steps[-1].id if n == 82 else "T99",))
        return rejection({82: "plan_cycle", 83: "duplicate_step", 84: "invalid_dependency"}[n],
                         lambda: validate(replace(plan, steps=tuple(steps))))
    state = {s.id: "PENDING" for s in plan.steps}
    if n == 97:
        state[plan.steps[0].id] = "BLOCKED"
        return rejection("no_progress", lambda: choose(plan, state))
    for step in plan.steps[:n-85]:
        state[step.id] = "COMPLETED"
    current = choose(plan, state)
    require(current == plan.steps[n-85], "wrong_order")
    return current.action


def check_record(n):
    index = RepositoryIndex(inputs("small"))
    book = Ledger(Catalog(Search(index)), "evidence check")
    row = book.catalog.source("shop.pricing:line_price")
    if n == 88:
        book.add("T01", row)
        require(book.export()[0]["start"] == 3, "missing_position")
        return "verified_source"
    if n == 89:
        return rejection("invalid_evidence", lambda: book.add("T01", {**row, "text": "stale"}))
    if n == 90:
        edge = book.catalog.link("shop.invoice:invoice_total", row["ref"])
        require(edge["line"] == 5, "missing_call_site")
        return "verified_call"
    return rejection("snapshot_changed",
                     lambda: index.assert_same({**index.files, row["path"]: "# changed"}))


def bench_row(key):
    require(key in TASKS, "unknown_task")
    n = int(key[1:])
    extra = {}
    if n <= 87 or n == 97:
        outcome = check_graph(n)
    elif n <= 90 or n == 98:
        outcome = check_record(n)
    else:
        case = {91: "P11", 92: "P12", 93: "P11", 94: "P03", 95: "P01",
                96: "P15", 99: "P14", 100: "P13"}[n]
        name, query = task(case)
        engine = Search(RepositoryIndex(inputs(name)))
        args = {}
        if n == 94:
            args["cap"] = 2
        if n == 95:
            ticks = iter([0, 0, 61])
            args["clock"] = lambda: next(ticks, 61)
        r = execute(engine, query, **args)
        outcome = r["status"]
        target = {94: "budget_exhausted", 95: "budget_exhausted", 96: "unsafe_task",
                  99: "insufficient_evidence"}.get(n, "completed")
        require(outcome == target and r["verified"] == (target == "completed"), "wrong_outcome")
        if n in (91, 92, 93, 100):
            require(r["revisions"] == 1 and r["chain"] and r["links"], "replan_missing")
        if n == 91:
            require(r["chain"][0] == "shop.pricing:line_price", "wrong_candidate")
        if n == 92:
            require(r["changes"][0]["reason"] == "output_limit" and r["reused"] > 0, "no_reuse")
        if n == 93:
            require(all("parcel" not in e["ref"] for e in r["evidence"]), "stale_evidence")
        if n in (95, 96):
            require(r["calls"] == 0, "unexpected_access")
        if n == 94:
            require(r["calls"] == 2, "budget_mismatch")
        if n == 100:
            require(len(engine.paths) == 128 and len(r["links"]) == 3 and
                    r["chain"][-1] == "shop.pricing:line_price" and r["reused"] == 3, "trace_failed")
        extra = {"steps": len(r.get("steps", [])) + r["discarded"],
                 **{k: r[k] for k in ("calls", "peak_request_bytes", "revisions", "reused", "chain")}}
    return {"kind": "planning", "outcome": outcome, "statuses": [outcome],
            "calls": 0, "steps": None, "peak_request_bytes": None, "files_written": [], **extra}
