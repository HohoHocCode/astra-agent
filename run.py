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
    for name in ("doctor", "demo", "agent", "coding", "supervisor", "test"):
        commands.add_parser(name)
    commands.add_parser("bench").add_argument("--task", metavar="S01..S40")
    commands.add_parser("project").add_argument("operation", choices=("inspect",))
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

    from astra.diagnostics import dry_run, snapshot
    from astra.protocol import AstraError
    try:
        if args.action == "doctor":
            report = dry_run(snapshot())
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
