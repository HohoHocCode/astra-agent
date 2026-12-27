"""Source-tree entry point. Example: python -I -B -S run.py demo."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "src"))


def main() -> int:
    parser = argparse.ArgumentParser(description="Astra — CPU-only tools")
    commands = parser.add_subparsers(dest="action", required=True)
    for name in ("demo", "agent", "coding", "supervisor", "test"):
        commands.add_parser(name)
    commands.add_parser("doctor").add_argument("operation", nargs="?", choices=("offline",))
    commands.add_parser("offline").add_argument("operation", choices=("build", "verify", "drill"))
    recovery = commands.add_parser("recovery").add_subparsers(dest="operation", required=True)
    recovery.add_parser("status")
    recovery.add_parser("demo")
    recovery.add_parser("restore").add_argument("transaction")
    commands.add_parser("bench").add_argument("--task", metavar="S01..S430")
    routes = commands.add_parser("routes", help="CPU-only 1.22 provider routing experiment")
    routes.add_argument("operation", choices=("planning", "memory"))
    routes.add_argument("--split", choices=("dev", "check"), default="dev")
    transfer = commands.add_parser("recovery-transfer").add_subparsers(
        dest="operation", required=True)
    for op in ("overview", "preflight", "preview", "coverage", "compare", "failures",
               "reliability", "evaluate", "report"):
        view = transfer.add_parser(op)
        if op == "report":
            view.add_argument("--format", choices=("json", "markdown"), default="json")
    study = commands.add_parser("search-recovery").add_subparsers(
        dest="operation", required=True)
    for op in ("overview", "preflight", "diagnose", "frontier", "simulate", "compare",
               "evaluate", "reliability", "report"):
        view = study.add_parser(op)
        if op in ("diagnose", "frontier", "simulate"):
            view.add_argument("--task", required=True, metavar="DEV_ID")
            view.add_argument("--calls", type=int, choices=(4, 6, 12), default=12)
        if op == "report":
            view.add_argument("--format", choices=("json", "markdown"), default="json")
    generalization = commands.add_parser("generalization").add_subparsers(
        dest="operation", required=True)
    for op in ("overview", "preflight", "preview", "history", "ablation", "evaluate",
               "reliability", "report"):
        view = generalization.add_parser(op)
        if op == "report":
            view.add_argument("--format", choices=("json", "markdown"), default="json")
    sandbox = commands.add_parser("sandbox").add_subparsers(dest="operation", required=True)
    for op in ("list", "preflight", "preview", "run", "evaluate", "recovery", "report"):
        view = sandbox.add_parser(op)
        if op in ("preview", "run", "report"):
            view.add_argument("--experiment", choices=("X01",), required=True)
        if op == "report":
            view.add_argument("--format", choices=("json", "markdown"), default="json")
    analysis = commands.add_parser("analysis").add_subparsers(dest="operation", required=True)
    for op in ("overview", "patterns", "causes", "proposals", "experiments", "evaluate"):
        view = analysis.add_parser(op)
        if op == "evaluate":
            view.add_argument("--split", choices=("dev", "check", "all"), default="all")
        else:
            view.add_argument("--dossier", metavar="DEV_ID")
        if op == "proposals":
            view.add_argument("--format", choices=("json", "markdown"), default="json")
        view.add_argument("--details", action="store_true")
    memory = commands.add_parser("memory").add_subparsers(dest="operation", required=True)
    for op in ("status", "verify", "consolidate", "backup", "drill"):
        memory.add_parser(op)
    memory.add_parser("search").add_argument("--task", required=True, metavar="P01..P24")
    memory_eval = memory.add_parser("evaluate")
    memory_eval.add_argument("--split", choices=("dev", "check", "all"), default="all")
    memory_eval.add_argument("--details", action="store_true")
    experience = commands.add_parser("experience").add_subparsers(dest="operation", required=True)
    for op in ("profile", "storage", "selective", "reliability", "retention"):
        experience.add_parser(op)
    for op in ("quality", "timeline", "lifecycle", "quality-evaluate"):
        diagnostic = experience.add_parser(op)
        diagnostic.add_argument("--split", choices=("dev", "check", "all"),
                                default="all" if op == "quality-evaluate" else "dev")
        if op == "quality-evaluate":
            diagnostic.add_argument("--details", action="store_true")
    sessions = experience.add_parser("session")
    sessions.add_argument("--storage", choices=("off", "session", "persistent", "persistent-session"),
                          default="session")
    storage = experience.add_parser("storage-workload")
    storage.add_argument("--split", choices=("dev", "check"), default="check")
    for op in ("evaluate", "compare", "workload"):
        exp = experience.add_parser(op)
        exp.add_argument("--split", choices=("dev", "check") if op == "workload" else ("dev", "check", "all"),
                         default="all" if op == "evaluate" else "check")
        if op == "evaluate":
            exp.add_argument("--details", action="store_true")
    plans = commands.add_parser("plan").add_subparsers(dest="operation", required=True)
    for op in ("create", "validate", "run", "graph"):
        command = plans.add_parser(op)
        command.add_argument("--task", required=True, metavar="P01..P24")
        if op == "run":
            command.add_argument("--memory", choices=("off", "read", "learn"), default="off")
            command.add_argument("--memory-policy", choices=("general", "exact", "stateless", "hybrid"))
            command.add_argument("--policy", choices=("fixed", "static", "adaptive"))
            command.add_argument("--calls", type=int, choices=range(1, 13), default=12)
        if op == "graph":
            command.add_argument("--executed", action="store_true")
    plans.add_parser("demo").add_argument("--scenario", required=True, choices=("replan",))
    plan_eval = plans.add_parser("evaluate")
    plan_eval.add_argument("--split", choices=("dev", "check", "all"), default="all")
    plan_eval.add_argument("--details", action="store_true")
    project = commands.add_parser("project").add_subparsers(dest="operation", required=True)
    project.add_parser("inspect")
    for op in ("index", "graph"):
        project.add_parser(op).add_argument("--size", choices=("small", "medium", "large"),
                                           default="large")
    for op in ("search", "context", "investigate"):
        command = project.add_parser(op)
        command.add_argument("--task", required=True, metavar="R01..R18")
        command.add_argument("--method", choices=("graph", "bm25", "keyword", "hybrid"),
                             default="graph")
        if op != "search":
            command.add_argument("--budget", choices=("micro", "compact", "standard"), default="compact")
    evaluation = project.add_parser("evaluate")
    evaluation.add_argument("--split", choices=("dev", "check", "all"), default="all")
    evaluation.add_argument("--details", action="store_true")
    commands.add_parser("coding-multi").add_argument(
        "operation", choices=("demo", "rollback", "recovery"))
    commands.add_parser("runtime").add_argument(
        "operation", choices=("check", "demo", "coding", "reliability"))
    sessions = commands.add_parser("session").add_subparsers(dest="operation", required=True)
    sessions.add_parser("start")
    sessions.add_parser("list")
    sessions.add_parser("resume").add_argument("session_id")
    args = parser.parse_args()
    if args.action == "test":
        import unittest
        suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
        if not suite.countTestCases():
            raise SystemExit("No tests found.")
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1

    if args.action == "doctor" and args.operation:
        try:
            from astra.environment import inspect
            report = inspect()
        except (ImportError, OSError, SyntaxError):
            report = {"mode": "offline-doctor", "status": "BLOCKED", "checks": {"source": False},
                      "live_launch_permitted": False, "inference": "UNKNOWN"}
        print(json.dumps(report, indent=2))
        return 0 if report["status"] in ("READY", "DEGRADED") else 1

    from astra.protocol import AstraError
    try:
        if args.action == "recovery-transfer":
            try:
                from astra.recovery_transfer_report import dispatch, markdown
                report = dispatch(args.operation)
            except (AstraError, OSError, ImportError, KeyError, ValueError, TypeError) as error:
                print(json.dumps(dict(verified=False, verdict="INVALID_EXPERIMENT",
                                      reason=getattr(error, "code", "transfer_unavailable"))))
                return 1
            print(markdown(report) if getattr(args, "format", "json") == "markdown"
                  else json.dumps(report, indent=2, allow_nan=False))
            return 0 if report["verified"] else 1
        if args.action == "search-recovery":
            try:
                from astra.recovery_report import dispatch, markdown
                report = dispatch(args.operation, getattr(args, "task", None),
                                  getattr(args, "calls", 12))
            except (AstraError, OSError, ImportError) as error:
                print(json.dumps(dict(verified=False, verdict="INVALID_EXPERIMENT",
                                      reason=getattr(error, "code", "recovery_unavailable"))))
                return 1
            print(markdown(report) if getattr(args, "format", "json") == "markdown"
                  else json.dumps(report, indent=2))
            return 0 if report["verified"] else 1
        if args.action == "generalization":
            try:
                from astra.generalization_runner import dispatch, markdown
            except ImportError as error:
                if error.name not in ("sqlite3", "_sqlite3"):
                    raise
                raise AstraError("memory_unavailable") from None
            report = dispatch(args.operation)
            print(markdown(report) if getattr(args, "format", "json") == "markdown"
                  else json.dumps(report, indent=2))
            return 0 if report["verified"] else 1
        elif args.action == "sandbox":
            try:
                from astra.sandbox_runner import dispatch, markdown
            except ImportError as error:
                if error.name not in ("sqlite3", "_sqlite3"):
                    raise
                raise AstraError("memory_unavailable") from None
            report = dispatch(args.operation, getattr(args, "experiment", "X01"))
            if getattr(args, "format", "json") == "markdown":
                print(markdown(report))
                return 0
        elif args.action == "analysis":
            try:
                from astra.self_analysis import evaluate as analyze, markdown
            except ImportError as error:
                if error.name not in ("sqlite3", "_sqlite3"):
                    raise
                raise AstraError("memory_unavailable") from None
            report = analyze(args.operation, getattr(args, "split", "dev"),
                             details=args.details, dossier=getattr(args, "dossier", None))
            if getattr(args, "format", "json") == "markdown":
                print(markdown(report))
                return 0
        elif args.action == "experience":
            try:
                from astra.experience_eval import evaluate, compare
                from astra.experience_workload import workload
                from astra.storage_profile import profile
                from astra.storage_scaling import scaling
                from astra.storage_workload import session_demo, storage_workload
                from astra.storage_policy import selective
                from astra.storage_reliability import reliability
                from astra.experience_retention import retention
                from astra.lifecycle_eval import evaluate as lifecycle
            except ImportError as error:
                if error.name not in ("sqlite3", "_sqlite3"):
                    raise
                raise AstraError("memory_unavailable") from None
            operations = {"profile": profile, "storage": scaling, "selective": selective,
                          "reliability": reliability, "retention": retention}
            if args.operation in operations:
                report = operations[args.operation]()
            elif args.operation in ("quality", "timeline", "lifecycle", "quality-evaluate"):
                report = lifecycle(args.split, mode=args.operation, details=getattr(args, "details", False))
            elif args.operation == "session":
                report = session_demo(args.storage)
            elif args.operation == "storage-workload":
                report = storage_workload(args.split)
            elif args.operation == "evaluate":
                report = evaluate(args.split, details=args.details)
            else:
                report = (compare if args.operation == "compare" else workload)(args.split)
        elif args.action == "memory":
            try:
                from astra.memory_cli import command as memory_command
            except ImportError:
                raise AstraError("memory_unavailable") from None
            report = memory_command(args)
        elif args.action == "plan":
            from astra.planning_report import command as plan_command
            report = plan_command(args)
        elif args.action == "offline":
            from astra.offline_package import offline
            report = offline(args.operation)
        elif args.action == "recovery":
            from astra.recovery_drill import recovery
            report = recovery(args.operation, getattr(args, "transaction", None))
        elif args.action == "doctor":
            from astra.diagnostics import dry_run, snapshot
            report = dry_run(snapshot())
        elif args.action == "project" and args.operation == "evaluate":
            from astra.retrieval_eval import evaluate
            report = evaluate(args.split, details=args.details)
        elif args.action == "project" and args.operation != "inspect":
            from astra.investigation import project as analyze_project
            options = {k: v for k, v in vars(args).items() if k not in ("action", "operation", "task")}
            report = analyze_project(args.operation, key=getattr(args, "task", None), **options)
        elif args.action in ("project", "coding-multi"):
            from astra.multi_coding import exercise
            task = {"inspect": "S29", "demo": "S40", "rollback": "S35", "recovery": "S39"}
            report = exercise(task[args.operation])
        elif args.action == "runtime":
            from astra.runtime import run_runtime
            report = run_runtime(args.operation)
        elif args.action == "bench":
            from astra.bench import run_bench
            report = run_bench(args.task)
        elif args.action == "routes":
            from astra.route_lab import memory, planning
            runner = memory if args.operation == "memory" else planning
            report = dict(split=args.split, experiment=args.operation, model_loaded=False,
                          results=runner(args.split))
        elif args.action == "session":
            from astra.sessions import list_sessions, resume, start
            directory = ROOT / "sessions"
            if args.operation == "resume":
                report = resume(directory, args.session_id)
            elif args.operation == "start":
                report = start(directory)
            else:
                report = list_sessions(directory)
        elif args.action == "supervisor":
            from astra.supervisor import run_supervisor
            report = run_supervisor()
        elif args.action == "coding":
            from astra.coding import run_coding
            report = run_coding()
        elif args.action == "agent":
            from astra.scenario import run_scenario
            report = run_scenario()
        else:
            from astra.demo import run_demo
            report = run_demo()
        print(json.dumps(report, indent=2))
        if args.action in ("experience", "analysis") and not report["safe"]:
            return 1
        if args.action == "plan" and report.get("status") not in (None, "completed"):
            return 1
        if report.get("status") in ("BLOCKED", "UNKNOWN", "RECOVERY_BLOCKED"):
            return 1
        if args.action == "bench" and report["passed"] != report["attempted"]:
            return 1
        return 0
    except AstraError as error:
        print(f"Astra stopped ({error.code})", file=sys.stderr)
        return 1
    except OSError:
        print("Local OS operation failed.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
