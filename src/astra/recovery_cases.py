"""Focused recovery probes and one shared Dev-only evaluation per smoke invocation."""
from dataclasses import replace
import json
from types import SimpleNamespace

from .evidence import Catalog, Ledger
from .protocol import AstraError, require
from .recovery_diagnosis import describe, reason_code
from .recovery_evaluation import run
from .recovery_feasibility import simulate
from .recovery_fixture import DEV
from .recovery_strategies import choose
from .relevance import Search
from .repository_index import RepositoryIndex
from .search_frontier import eligible, inspect
from .task_decomposer import decompose
from .task_understanding import Goal

_NAMES = (
    "completed_reason", "stalled_route", "unsafe_stop", "status_mismatch", "no_viable_route",
    "call_limit", "early_exhaustion", "output_limit", "attempt_limit", "remaining_budget",
    "known_points", "terminal_read", "projected_lockout", "scarce_budget", "no_options",
    "short_budget", "spent_attempt", "spent_revisions", "step_ceiling", "depth_ceiling",
    "shallow_choice", "budget_choice", "neutral_index", "direct_escape", "edge_tie",
    "retained_prefix", "retired_descendants", "discard_scope", "foreign_task", "pure_projection",
    "same_prefix", "different_prefix", "one_probe", "terminal_fallback", "ambiguous_target",
    "dev_only", "paired_orders", "call_bounds", "adaptive_parity", "index_parity",
    "verified_cleanup", "verified_rollback", "cap_four_parity", "witnesses", "opportunities",
    "strict_json", "rates", "timing", "accounted_gains", "dev_verdict",
)


def _rejected(fn, code):
    try:
        fn()
    except AstraError as exc:
        return exc.code == code
    return False


def _diagnosis(n):
    report = dict(calls=5, call_budget=6, observations=[], revisions=1, reused=1, discarded=2)
    if n == 331:
        return describe(dict(report, status="completed"), None, [])["failure_reason"] is None
    if n == 332:
        return reason_code("no_progress", 5, 6) == "NO_PROGRESS"
    if n == 333:
        return reason_code("unsafe_task", 0, 6) == "UNSAFE_TASK"
    if n == 334:
        return _rejected(lambda: describe(dict(report, status="completed"), "attempt_limit", []),
                         "recovery_status_mismatch")
    decision = dict(reason="insufficient_evidence", points=[], no_feasible_route=True)
    info = describe(dict(report, status=decision["reason"]), decision["reason"], [decision])
    return (info["no_feasible_route"] and info["failure_reason"] == "INSUFFICIENT_EVIDENCE"
            and info["dead_ends"] == 1 and info["opportunities"] == 0)


def _budget(n):
    if n == 336:
        return reason_code("budget_exhausted", 4, 4) == "CALL_LIMIT"
    if n == 337:
        return _rejected(lambda: reason_code("budget_exhausted", 3, 4),
                         "unexplained_budget_exhaustion")
    if n == 338:
        return reason_code("budget_exhausted", 3, 4, "output_limit") == "OUTPUT_LIMIT"
    report = dict(status="budget_exhausted", calls=5, call_budget=12, observations=[],
                  revisions=2, reused=1, discarded=2)
    if n == 339:
        return describe(report, "attempt_limit", [])["failure_reason"] == "ATTEMPT_LIMIT"
    info = describe(report, "revision_limit", [])
    return (info["failure_reason"] == "REVISION_LIMIT" and info["calls_remaining"] == 7
            and info["revisions_remaining"] == 0)


def _control():
    """One failed read at hop two, two live reads, and two known alternatives."""
    goal = Goal("trace_execution", ("start", "end"))
    plan = decompose(goal)
    state = {step.id: "PENDING" for step in plan.steps}
    state.update(T01="DONE", T02="DONE", T03="DONE", T04="DONE", T05="FAILED")
    files = {"src/m.py": "def start(): return dead()\ndef dead(): return None\n"}
    catalog = Catalog(Search(RepositoryIndex(files)))
    book = Ledger(catalog, "trace")
    book.add("T03", catalog.source("m:start"))
    book.add("T04", catalog.source("m:dead"))
    return SimpleNamespace(goal=goal, plan=plan, state=state, book=book, cap=12, calls=5,
                           used=len(plan.steps)+1, changes=["prior"], visited=set(),
                           alternatives={"T04": ["m:shortcut"], "T05": ["m:detour"]})


def _view(control):
    return inspect(control, control.plan.steps[4])


def _frontier(n):
    c = _control()
    if n == 341:
        c.alternatives["T06"] = ["m:future"]
        return [p["step"] for p in _view(c)["points"]] == ["T04", "T05"]
    if n == 342:
        c.alternatives["T05"] = ["m:end"]
        last = _view(c)["points"][-1]
        return last["terminal"] and last["min_reads"] == 1
    if n == 343:
        view = _view(c)
        return view["lockout"] == "REVISION_LIMIT" and eligible(c.goal, view)
    if n == 344:
        c.cap = 6
        view = _view(c)
        return view["no_feasible_route"] and not eligible(c.goal, view)
    c.alternatives.clear()
    view = _view(c)
    return view["no_feasible_route"] and not view["points"]


def _feasibility(n):
    c = _control()
    step = c.plan.steps[3]
    if n == 347:
        step = replace(step, attempt=2)
    if n == 350:
        step = c.plan.steps[5]
    result = simulate(c.plan, c.state, step, 12 if n == 349 else c.used,
                      2 if n == 348 else 1, 1 if n == 346 else 7, 2, list(c.book.records))
    blockers = ("CALL_LIMIT", "ATTEMPT_LIMIT", "REVISION_LIMIT", "STEP_LIMIT", "DEPTH_LIMIT")
    return not result["feasible"] and result["blocker"] == blockers[n - 346]


def _catalog():
    return SimpleNamespace(rows=["m:shortcut", "m:detour", "m:end"],
                           edges={("m:shortcut", "m:end")})


def _strategy(n):
    c, catalog = _control(), _catalog()
    arm = ("shallow", "budget", "index", "r01", "r01")[n - 351]
    if n == 351:
        c.alternatives["T05"] = ["m:end"]
    if n == 355:
        catalog.edges.add(("m:detour", "m:end"))
    decision = choose(arm, c.goal, _view(c), catalog, False)
    if n in (351, 352):
        return decision["chosen"] == "T04" and decision["checks"] == 0
    if n == 353:
        return decision["checks"] == 2 and decision["chosen"] == "T05"
    if n == 354:
        return decision["chosen"] == "T04" and decision["strategy"] == "direct_escape"
    return decision["edges"] == [True, True] and decision["chosen"] == "T05"


def _evidence(n):
    c = _control()
    before = c.plan.wire(), dict(c.state), c.book.export()
    first, last = _view(c)["points"]
    if n == 356:
        return first["retained"] == ["T03"] and last["retained"] == ["T03", "T04"]
    if n == 357:
        return first["replaced"] == ["T04", "T05"] and first["invalidated"] == ["T04"]
    if n == 358:
        c.book.discard(first["replaced"])
        return [row["ref"] for row in c.book.export()] == ["m:start"]
    if n == 359:
        other = Ledger(c.book.catalog, "different")
        return _rejected(lambda: other.check(c.book.records["T03"]), "invalid_evidence")
    return before == (c.plan.wire(), c.state, c.book.export())


def _loops(n):
    c = _control()
    if n in (361, 362):
        prefix = "m:start" if n == 361 else "m:other"
        c.visited.add(("read_scope", json.dumps({"ref": "m:shortcut"}), (prefix,)))
        first = _view(c)["points"][0]
        if n == 361:
            return not first["feasible"] and first["blocker"] == "NO_PROGRESS"
        return first["feasible"] and first["blocker"] is None
    catalog = _catalog()
    if n == 364:
        c.alternatives["T05"] = ["m:end"]
    if n == 365:
        catalog.rows.append("other:end")
    result = choose("r01", c.goal, _view(c), catalog, probed=n == 363)
    return result["checks"] == 0 and result["chosen"] == "T05" and result["edges"] is None


def _evaluation(n, report):
    dev = report["splits"]["dev"]
    if n == 366:
        return set(report["splits"]) == {"all", "dev"} and report["splits"]["all"] == dev
    if n == 367:
        return (report["trials"] == 480 and len(dev["methods"]) == 5
                and all(m["pairs"] == 48 and m["runs"] == 96 for m in dev["methods"].values()))
    if n == 368:
        return all(m["calls"] <= int(cap)*m["pairs"] and m["revisions"] <= 2*m["pairs"]
                   for cap, block in dev["by_cap"].items() for m in block["methods"].values())
    if n == 369:
        return report["parity_checks"] == 48
    for block in dev["by_cap"].values():
        a, i, r = (block["methods"][arm] for arm in ("adaptive", "index", "r01"))
        if i["index_checks"] != r["index_checks"] or any(
                a[k] != i[k] for k in ("correct", "calls", "revisions", "context_bytes", "evidence_bytes")):
            return False
    return True


def _recovery(n, report):
    if n == 371:
        return report["cleanup_verified"] is True
    if n == 372:
        return report["rollback_verified"] is True
    dev = report["splits"]["dev"]
    if n == 373:
        return dev["by_cap"]["4"]["cap4_changes"] == 0
    if n == 374:
        cases = dev["preventable_cases"]
        return (len(cases) == dev["preventable_failures"]
                and all(case["key"] in DEV and case["arms"]
                        and set(case["arms"]) <= {"shallow", "budget", "r01"}
                        and case in dev["by_cap"][str(case["cap"])]["preventable_cases"]
                        for case in cases))
    stats = report["diagnostics"]
    return (stats.keys() == dev["methods"].keys()
            and all(0 <= d["opportunities"] <= d["dead_ends"] for d in stats.values()))


def _reporting(n, report):
    dev = report["splits"]["dev"]
    if n == 376:
        json.dumps(report, allow_nan=False)
        return True
    if n == 377:
        return all(m["correct"] == m["solved"] + m["correct_refusals"]
                   and m["answerable"] + m["refusals"] == m["pairs"]
                   and m["accuracy"] == m["correct"]/m["pairs"]
                   for m in dev["methods"].values())
    if n == 378:
        return (dev["methods"]["adaptive"]["paired_ms_vs_adaptive"] == 0
                and all(0 <= m["p50_ms"] <= m["p95_ms"] for m in dev["methods"].values()))
    if n == 379:
        return (dev["gains"] == len(dev["gain_cases"])
                and dev["methods"]["r01"]["correct"] - dev["methods"]["adaptive"]["correct"]
                == dev["gains"] - dev["lost_correct"])
    return (report["verdict"] in ("REGRESSION", "INCONCLUSIVE")
            and report["check_gains_12"] == 0 and not report["gain_families"])


_GROUPS = (("diagnosis", _diagnosis), ("budget", _budget), ("frontier", _frontier),
           ("feasibility", _feasibility), ("strategy", _strategy), ("evidence", _evidence),
           ("loops", _loops), ("evaluation", _evaluation), ("recovery", _recovery),
           ("reporting", _reporting))


def _dev(cache):
    if not cache:
        try:
            cache["report"] = run(DEV)
        except AstraError as exc:
            cache["error"] = exc.code
        except OSError:
            cache["error"] = "local_io"
    if "error" in cache:
        raise AstraError(cache["error"])
    report = cache["report"]
    require(report["cleanup_verified"] is True, "recovery_cleanup")
    return report


def bench_row(key, cache=None):
    n = int(key[1:])
    require(331 <= n <= 380, "unknown_task")
    group, check = _GROUPS[(n - 331) // 5]
    name = _NAMES[n - 331]
    passed = check(n) if n < 366 else check(n, _dev({} if cache is None else cache))
    require(passed, "recovery_regression")
    return {"kind": "search_recovery", "group": group, "steps": None, "calls": None,
            "peak_request_bytes": None, "outcome": name, "statuses": [name],
            "cleanup_verified": True, "model_loaded": False, "review_required": True,
            "automatic_changes": 0, "private_store": False}
