"""Scripted checkout migrations with independent disk, suite and lifecycle checks."""
from __future__ import annotations

import difflib
import time

from . import checkout_suite as s
from .agent import Limits, run
from .change_manager import ChangeManager
from .mock import FixtureHandler, USAGE, chunk, sse
from .multi_fixture import ANALYSIS, CHANGES, CheckoutRegistry
from .process_backend import ProcessBackend
from .recovery_journal import DurableCheckout
from .protocol import MODEL, AstraError, ToolCall, encode, parse_object, require
from .scenario import _call
from .winjob import peak_working_set_mib

LIMITS = Limits(steps=20, calls=18, errors=1, seconds=60, generated_tokens=1024,
                context_bytes=65_536)
TASKS = {
    "S26": "Inspect the checkout project.",
    "S27": "Find the calculation function.",
    "S28": "Locate invoice dependencies.",
    "S29": "Trace the impact of a pricing change.",
    "S30": "Plan quantity support.",
    "S31": "Review the combined quantity patch.",
    "S32": "Support quantities across pricing and invoicing.",
    "S33": "Support quantities and reject invalid quantity types and negative values.",
    "S34": "Reject an incomplete implementation.",
    "S35": "Check that a minimum-price edit breaks the free-item contract and rolls back.",
    "S36": "Recover from a second-file write failure.",
    "S37": "Reject changes after an external fixture edit.",
    "S38": "Exercise a worker exit after applying a quantity change.",
    "S39": "Recover from a free-item regression with a new quantity plan.",
    "S40": "Inspect checkout, migrate all three modules and verify validated quantities.",
}
AGENT_CASES = {"S32", "S33", "S35", "S38", "S39", "S40"}
SYMBOL = "calculate_total"
INSPECT = [
    ("get_project_structure", {}),
    ("list_symbols", {"path": s.PRICE}),
    ("find_definition", {"symbol": SYMBOL}),
    ("find_references", {"symbol": SYMBOL}),
    ("get_dependencies", {"path": s.INVOICE}),
    ("get_impact", {"symbol": SYMBOL}),
]


def _objective(key):
    return "validated_quantity" if key in ("S33", "S40") else "quantity"


def _plan(objective, price):
    paths = s.TARGETS[objective]
    variants = (price, "forward_quantity", "check_quantity")
    return [
        ("plan_changes", {"objective": objective, "targets": list(paths), "checks": list(s.CHECKS)}),
        *(("propose_edit", {"path": p, "variant": v}) for p, v in zip(paths, variants)),
        ("validate_changes", {}), ("preview_changes", {}), ("apply_changes", {}),
        ("run_tests", {"phase": "verify"}),
    ]


def _steps(key):
    objective = _objective(key)
    paths = s.TARGETS[objective]
    steps = list(INSPECT if key == "S40" else INSPECT[-1:])
    steps.extend(("read_file", {"path": p, "start": 1, "end": 30}) for p in paths)
    steps.append(("run_tests", {"phase": "baseline"}))
    if key in ("S35", "S39"):
        steps.extend(_plan(objective, "minimum_price"))
    if key != "S35":
        steps.extend(_plan(objective, "validated" if paths == s.TRIPLE else "multiply"))
    return steps


def _review(actions, results):
    """Derive expected hunks from the observed source and selected template for each path."""
    inputs, replacements = {}, {}
    for (name, args), response in zip(actions, results, strict=True):
        if name == "read_file":
            inputs[args["path"]] = [line + "\n" for line in response["lines"]]
        elif name == "plan_changes":
            replacements = {}
        elif name == "propose_edit":
            require(response == args, "unexpected_proposal")
            path = args["path"]
            replacements[path] = s.EDITS[path][args["variant"]].splitlines(True)
    expected = "".join(line for path, after in replacements.items()
                       for line in difflib.unified_diff(inputs[path], after,
                                                      "a/" + path, "b/" + path))
    require(expected and results[-1]["diff"] == expected, "unexpected_diff")
    return results[-1]["change_id"]


def handler(*, on_crash=None):
    class CheckoutHandler(FixtureHandler):
        def reply(self, body):
            require(body["model"] == MODEL and body["stream"] is True, "wire")
            require({t["function"]["name"] for t in body["tools"]} == ANALYSIS | CHANGES,
                    "wrong_grants")
            history = body["messages"]
            key = next((k for k in AGENT_CASES if TASKS[k] == history[1]["content"]), None)
            require(key and (key == "S38") == (on_crash is not None), "wrong_task")
            steps = _steps(key)
            results = []
            for msg in history:
                if msg["role"] == "tool":
                    require(msg["tool_call_id"] == f"step_{len(results) + 1}", "result_id")
                    outcome = parse_object(msg["content"])
                    require(outcome.get("ok") and not outcome["truncated"], "missing_evidence")
                    results.append(outcome["data"])
            n = len(results)
            if n == len(steps):
                answer = "restored" if results[-1]["restored"] else "verified"
                return "text/event-stream", sse(chunk({"content": answer}), chunk({}, "stop"),
                                                chunk(usage=USAGE))
            name, args = steps[n]
            if name == "plan_changes":
                previous = results[-1]
                require(not previous["success"], "unexpected_success")
                if previous["phase"] == "verify":
                    require(previous["restored"] and previous["checks"]["regression"]["passed"] == 3,
                            "wrong_recovery")
                impact = results[[action for action, _ in steps].index("get_impact")]
                require(not impact["unknown"] and set(impact["source"]) <= set(args["targets"]),
                        "impact_mismatch")
            if name == "apply_changes":
                args = {"change_id": _review(steps[:n], results)}
            if on_crash and name == "run_tests" and args["phase"] == "verify":
                require(results[-1]["applied"] == list(s.PAIR), "no_changes")
                on_crash()
            return "text/event-stream", _call(n + 1, name, **args)
    return CheckoutHandler


def verify(key, manager, tools, result):
    strict = key in ("S33", "S40")
    paths = s.TRIPLE if strict else s.PAIR
    attempts = 2 if key == "S39" else 1
    expected = (["get_project_structure", "list_symbols", "find_definition",
                 "find_references", "get_dependencies"] if key == "S40" else [])
    expected += ["get_impact"] + ["read_file"] * len(paths) + ["run_tests"]
    expected += (["plan_changes"] + ["propose_edit"] * len(paths)
                 + ["validate_changes", "preview_changes", "apply_changes", "run_tests"]) * attempts
    require([event["tool"] for event in tools.trace] == expected
            and all(event["status"] == "ok" for event in tools.trace), "dispatch_mismatch")
    require([(row.step, row.tool, row.status, row.reused) for row in result.trace]
            == [(i, name, "ok", False) for i, name in enumerate(expected, 1)]
            and result.steps == len(expected) + 1, "trajectory_mismatch")
    require(tools.reads == set(paths), "read_mismatch")
    wanted = dict(manager.original)
    if key != "S35":
        wanted[s.PRICE] = s.STRICT_PRICE if strict else s.NEW_PRICE
        wanted[s.INVOICE] = s.NEW_INVOICE
        if strict:
            wanted[s.VALIDATION] = s.NEW_VALIDATION
    require(result.answer == ("restored" if key == "S35" else "verified"), "answer_mismatch")
    require(manager.state == result.answer and manager.snapshot() == wanted, "disk_mismatch")
    require(manager.writes == list(paths) * attempts and len(set(manager.diffs)) == attempts,
            "write_mismatch")
    desired = [(4, 0, 0, 4)]
    if key in ("S35", "S39"):
        desired.append((4, 2, 3, 3))
    if key != "S35":
        desired.append((4, 4 if strict else 2, 3, 4))
    observed = [tuple(test["checks"][c]["passed"] for c in s.CHECKS) for test in manager.tests]
    require(observed == desired and len(manager.plans) == attempts
            and manager.tests[0]["phase"] == "baseline"
            and all(t["phase"] == "verify" for t in manager.tests[1:])
            and manager.tests[-1]["success"] == (key != "S35"), "suite_mismatch")
    restores = [list(reversed(paths))] if key in ("S35", "S39") else []
    require(manager.restorations == restores, "rollback_mismatch")


def _agent_case(key, manager, tools):
    worker = ProcessBackend("multi_crash" if key == "S38" else "multi")
    try:
        with worker:
            result = run(worker, tools, TASKS[key], LIMITS)
    except AstraError as error:
        if key != "S38" or error.code not in ("transport", "worker_exited"):
            raise
        require(worker.metrics.get("exit_code") == 17 and worker.metrics["cleanup_verified"]
                and manager.state == "applied" and manager.writes == list(s.PAIR)
                and len(manager.tests) == 1, "unexpected_crash")
        manager.rollback()
        require(manager.snapshot() == manager.original
                and manager.restorations == [list(reversed(s.PAIR))], "rollback_mismatch")
        return {"outcome": "worker_exit_restored", "worker_exit": 17}
    require(key != "S38" and worker.metrics["cleanup_verified"], "unexpected_exit")
    verify(key, manager, tools, result)
    return {"outcome": result.answer, "steps": result.steps,
            "peak_request_bytes": result.context.max_request_bytes,
            "worker_job_peak_mib": worker.metrics["worker_job_peak_mib"]}


class _WriteFailure(ChangeManager):
    def _install(self, staged, name):
        if name == s.INVOICE and self.state == "applying":
            raise AstraError("write_failed")
        super()._install(staged, name)


def _direct_case(key, m, tools):
    def call(name, args, expected="ok"):
        req = ToolCall(f"inspect_{len(tools.trace)}", name, encode(args).decode())
        row = tools.dispatch(req)
        require(not row["truncated"] and row.get("error", "ok") == expected, "wrong_status")
        return row.get("data")

    if key == "S26":
        paths = call(*INSPECT[0])["paths"]
        require(paths == sorted(m.original), "wrong_tree")
        return {"outcome": "discovered", "paths": paths}
    if key == "S27":
        symbols = call(*INSPECT[1])["symbols"]
        definition = call(*INSPECT[2])
        require(definition == {"path": s.PRICE, "name": SYMBOL, "line": 3, "kind": "FunctionDef"}
                and len(symbols) == 1 and symbols[0]["name"] == SYMBOL, "wrong_definition")
        return {"outcome": "located", "definition": definition}
    if key == "S28":
        refs = call(*INSPECT[3])
        deps = call(*INSPECT[4])
        require({"path": s.INVOICE, "line": 4} in refs["references"] and not refs["unknown"]
                and deps == {"imports": [s.PRICE], "status": "static"}, "wrong_dependencies")
        return {"outcome": "dependencies_checked", "references": refs, "dependencies": deps}
    if key == "S29":
        rows = [call(*action) for action in INSPECT]
        require(rows[0]["paths"] == sorted(m.original), "wrong_tree")
        require(rows[1]["symbols"][0]["name"] == SYMBOL and rows[2]["path"] == s.PRICE
                and rows[2]["line"] == 3, "wrong_definition")
        require({"path": s.INVOICE, "line": 4} in rows[3]["references"]
                and rows[4] == {"imports": [s.PRICE], "status": "static"}, "wrong_dependencies")
        require(rows[5] == {"source": sorted(s.PAIR), "unknown": [],
                            "tests": sorted(p for p in m.original if p.startswith("tests/"))},
                "wrong_impact")
        return {"outcome": "inspected", "paths": rows[0]["paths"], "definition": rows[2],
                "references": rows[3], "dependencies": rows[4], "impact": rows[5]}

    if key in ("S36", "S37"):
        call("run_tests", {"phase": "baseline"})
    actions = _plan("quantity", "multiply")
    plan = call(*actions[0])
    require(plan["targets"] == list(s.PAIR) and plan["checks"] == list(s.CHECKS), "wrong_plan")
    if key == "S30":
        return {"outcome": "planned", "plan": plan}
    call(*actions[1])
    if key == "S34":
        call("validate_changes", {}, "incomplete_changes")
        require(not m.writes and m.snapshot() == m.original, "unexpected_write")
        return {"outcome": "incomplete_changes"}
    call(*actions[2])
    call(*actions[3])
    preview = call(*actions[4])
    require(preview["diff"].count("@@ -") == 2 and not m.writes and m.snapshot() == m.original,
            "wrong_preview")
    if key == "S31":
        return {"outcome": "previewed"}
    change = {"change_id": preview["change_id"]}
    if key == "S36":
        call("apply_changes", change, "write_failed")
        require(m.writes == [s.PRICE] and m.restorations == [[s.PRICE]]
                and m.snapshot() == m.original, "rollback_mismatch")
        return {"outcome": "write_failure_restored"}
    require(key == "S37", "unknown_task")
    stale = m.original[s.INVOICE].encode() + b"# external fixture change\n"
    (m.root / s.INVOICE).write_bytes(stale)
    call("apply_changes", change, "fixture_changed")
    require(not m.writes and m._read(s.INVOICE) == stale
            and m._read(s.PRICE) == m.original[s.PRICE].encode(), "unexpected_write")
    return {"outcome": "stale_rejected"}


def exercise(key):
    require(key in TASKS, "unknown_task")
    started = time.monotonic()
    factory = DurableCheckout if key in AGENT_CASES else ChangeManager
    if key == "S36":
        factory = _WriteFailure
    with factory(_objective(key)) as manager:
        tools = CheckoutRegistry(manager, read_only=key in ("S26", "S27", "S28", "S29"))
        detail = (_agent_case if key in AGENT_CASES else _direct_case)(key, manager, tools)
        restored = manager.restorations.copy()
    require(manager.cleaned_up, "cleanup_failed")
    return {"id": key, "mode": "scripted-checkout", "model_loaded": False, "verified": True,
            "fixture_removed": True, "objective": manager.objective, "calls": len(tools.trace),
            "trace": tools.trace, "files_read": sorted(tools.reads),
            "files_written": sorted(set(manager.writes)), "attempts": manager.attempts,
            "plans": manager.plans, "diffs": manager.diffs, "tests": manager.tests,
            "rollback_order": restored,
            "wall_ms": round((time.monotonic() - started) * 1000, 2),
            "parent_peak_working_set_mib": peak_working_set_mib(), **detail}


def bench_row(key):
    report = exercise(key)
    return {"kind": "multi", "steps": report.get("steps", report["calls"]),
            "peak_request_bytes": report.get("peak_request_bytes"),
            "statuses": [item["status"] for item in report["trace"]],
            "rollbacks": len(report["rollback_order"]),
            **{k: report[k] for k in ("calls", "outcome", "attempts", "files_written",
                                      "tests", "fixture_removed")}}
