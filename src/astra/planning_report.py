"""CLI representations for synthetic plans and their execution history."""
from .plan_schema import MAX_CALLS, VERSION
from .plan_validator import validate
from .planning_engine import execute, selected
from .planning_fixture import inputs, task
from .relevance import Search
from .repository_index import RepositoryIndex
from .task_decomposer import decompose
from .task_understanding import understand


def diagram(plan, result=None):
    lines = ["flowchart TD"]
    steps = result["steps"] if result else plan.wire()["steps"]
    for step in steps:
        tag = step["id"]
        label = f"{tag} {step['action']} {step.get('status', '')}".strip()
        lines.append(f'    {tag}["{label}"]')
        for parent in step["depends_on"]:
            lines.append(f"    {parent} --> {tag}")
    if result:
        for change in result["changes"]:
            for old, new in change["replaced"].items():
                lines.append(f'    {old}["{old} replaced"] -. {change["reason"]} .-> {new}')
    return "\n".join(lines)


def conclusion(result):
    if not result["verified"]:
        return {"finding": result["status"], "citations": []}
    chain = result["chain"]
    rows = {e["ref"]: e for e in result["evidence"]}
    intent = result["intent"]
    finding = {"find_tests": "direct or indirect static test reference",
               "trace_bug": "static path only, runtime cause unconfirmed",
               "trace_execution": "static call path",
               "impact_analysis": "reverse static call path",
               "compare_implementations": "definition comparison",
               "explain_module": "module imports and resolved calls",
               "locate_symbol": "definition located"}[intent]
    conclusion = {"finding": finding, "citations": [rows[r]["id"] for r in chain]}
    if intent in ("compare_implementations", "explain_module"):
        conclusion["definitions"] = [
            {k: rows[r][k] for k in ("ref", "imports", "callees", "callers", "unknown")}
            for r in chain]
    return conclusion


def command(args):
    if args.operation == "evaluate":
        from .planning_eval import evaluate
        return evaluate(args.split, details=args.details)
    key = "P11" if args.operation == "demo" else args.task
    size, query = task(key)
    goal = understand(query)
    header = {"mode": "plan-" + args.operation, "version": VERSION, "task": key, "query": query,
              "snapshot_name": size, "intent": goal.intent, "model_loaded": False,
              "files_written": [], "permissions": ["read_only"]}
    if goal.intent in ("unsafe", "unknown"):
        return {**header, "valid": False, "verified": False, "calls": 0,
                "status": "unsafe_task" if goal.intent == "unsafe" else "insufficient_evidence"}
    plan = validate(decompose(goal))
    if args.operation in ("create", "validate"):
        return {**header, "plan": plan.wire(), "valid": True, "calls": 0}
    if args.operation == "graph" and not args.executed:
        return {**header, "mermaid": diagram(plan), "calls": 0}
    files = inputs(size)
    engine = Search(RepositoryIndex(files))
    cap = getattr(args, "calls", MAX_CALLS)
    policy = getattr(args, "policy", None) or selected(cap)
    memory = getattr(args, "memory", "off")
    strategy = getattr(args, "memory_policy", None)
    if strategy and (memory == "off" or (memory == "learn" and strategy == "stateless")):
        from .protocol import AstraError
        raise AstraError("invalid_memory_mode")
    if memory == "off":
        result = execute(engine, query, policy, cap)
    else:
        try:
            from .memory_planner import experience_run
        except ImportError as error:
            if error.name not in ("sqlite3", "_sqlite3"):
                raise
            # The deterministic size check is independent of SQLite.
            from .memory_retrieval import preflight
            size = preflight() if policy == "adaptive" and strategy == "hybrid" else None
            result = execute(engine, query, policy, cap, advice=size)
            result["memory"] = {"state": "UNAVAILABLE", "stored": False}
            if size is not None:
                result["memory"].update(strategy="hybrid", reason="sqlite_unavailable",
                                        memory_checked=False, memory_applied=False,
                                        candidate_reordered=False, size_applied=bool(size.applied),
                                        evidence_reverified=result["verified"])
        else:
            result = experience_run(engine, query, "tickets" if size == "tickets" else "shop",
                                    mode=memory, planner=policy, cap=cap, policy=strategy or "general")
    engine.index.assert_same(files)
    if args.operation in ("demo", "graph"):
        result["mermaid"] = diagram(plan, result)
    return {**header, **result, "conclusion": conclusion(result)}
